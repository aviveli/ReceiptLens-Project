"""DSPy and LiteLLM adapters for vision extraction and text-only categorization."""

import logging
from base64 import b64encode
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import isfinite
from time import perf_counter_ns
from typing import Any, Literal, TypeVar

import dspy
from litellm import completion, completion_cost
from litellm.types.utils import ModelResponse
from openai import APIConnectionError, APIError, APITimeoutError
from opentelemetry import trace
from opentelemetry.trace import Span, SpanKind, StatusCode, Tracer
from pydantic import BaseModel, ConfigDict, ValidationError

from services.ai.contracts import CategorySuggestion, LineItem, ReceiptExtraction, ReviewReason
from services.ai.extraction import CallKind, ModelReading, ReadingFailure, current_call_attempt
from services.ai.signatures_v2 import (
    ArithmeticRetrySignature,
    CategorySuggestionSignature,
    FormatRepairSignature,
    ReceiptExtractionSignature,
)

DEFAULT_MODEL = "openai/gpt-6-luna"
_LOGGER = logging.getLogger(__name__)
_TRACER = trace.get_tracer(__name__)
_Parsed = TypeVar("_Parsed")
_PROMPTS: dict[CallKind, tuple[type[dspy.Signature], str | None]] = {
    CallKind.EXTRACT: (ReceiptExtractionSignature, None),
    CallKind.REPAIR: (FormatRepairSignature, "validation_errors"),
    CallKind.RETRY: (ArithmeticRetrySignature, "violated_constraints"),
}


class _ExtractionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    extraction: ReceiptExtraction


def _response_schema(contract: type[BaseModel], name: str) -> dict[str, Any]:
    def make_strict(node: Any) -> None:
        if isinstance(node, dict):
            for key in ("default", "format", "pattern"):
                node.pop(key, None)
            if "properties" in node:
                node["required"] = list(node["properties"])
            for value in node.values():
                make_strict(value)
        elif isinstance(node, list):
            for value in node:
                make_strict(value)

    # Use a provider-compatible schema and still validate each response locally.
    schema = contract.model_json_schema(mode="serialization")
    make_strict(schema)
    return {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}


def _parse_extraction(raw: str) -> ReceiptExtraction:
    return _ExtractionResponse.model_validate_json(raw, context={"model_output": True}).extraction


def _validation_hint(error: ValidationError) -> str:
    messages = []
    for detail in error.errors(include_input=False, include_context=False, include_url=False):
        loc = detail["loc"]
        path = "extraction"
        if len(loc) > 1 and loc[0] == "extraction" and loc[1] in ReceiptExtraction.model_fields:
            path += f".{loc[1]}"
            if loc[1] == "line_items" and len(loc) > 2 and isinstance(loc[2], int):
                path += f"[{loc[2]}]"
                if len(loc) > 3 and loc[3] in LineItem.model_fields:
                    path += f".{loc[3]}"
        reason = {
            "json_invalid": "expected a JSON object",
            "missing": "required field missing",
            "extra_forbidden": "unexpected field",
            "tuple_type": "expected an array of line items",
            "model_type": "expected an object",
            "string_type": "expected a string or null",
            "string_pattern_mismatch": "expected an uppercase three-letter currency code",
        }.get(detail["type"], "value does not match the required format")
        if detail["type"] == "value_error":
            if path == "extraction.date":
                reason = "expected a valid YYYY-MM-DD date"
            elif path == "extraction.discount":
                reason = "expected a non-negative decimal string"
            else:
                reason = "expected a decimal string"
        messages.append(f"{path}: {reason}")
    return "\n".join(dict.fromkeys(messages))


def _retry_after(error: APIError) -> float:
    header = None
    seen: set[BaseException] = set()
    current: BaseException | None = error
    # LiteLLM can wrap a 429 in an error with an empty response.
    while current is not None and current not in seen and header is None:
        seen.add(current)
        for headers in (
            getattr(current, "headers", None), getattr(getattr(current, "response", None), "headers", None),
        ):
            if headers:
                header = next((str(value) for key, value in headers.items() if key.lower() == "retry-after"), None)
                if header is not None:
                    break
        current = current.__cause__ or current.__context__
    if header is None:
        return 2.0
    try:
        seconds = float(header)
    except ValueError:
        try:
            seconds = (parsedate_to_datetime(header) - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return 2.0
    return min(10.0, max(0.0, seconds)) if isfinite(seconds) else 2.0


def _provider_failure(error: APIError | TimeoutError | ConnectionError) -> ReadingFailure:
    reason = ReviewReason.EXTRACTION_FAILED
    status = getattr(error, "status_code", None)
    if isinstance(error, (APITimeoutError, TimeoutError)):
        return ReadingFailure(reason, "Model call timed out", retry_delay=2.0)
    if isinstance(error, (APIConnectionError, ConnectionError)):
        return ReadingFailure(reason, "Model connection failed", retry_delay=2.0)
    body = getattr(error, "body", None)
    if isinstance(body, dict):
        details = body.get("error", body)
        if isinstance(details, dict) and details.get("code") in ("model_not_found", "unknown_model", "invalid_model"):
            _LOGGER.error("Configured model is unknown to the provider (HTTP %s)", status)
            return ReadingFailure(reason, "Configured model is unknown to the provider")
    if status == 429 and isinstance(error, APIError):
        return ReadingFailure(reason, "Model rate limit reached", retry_delay=_retry_after(error))
    if isinstance(status, int) and 500 <= status < 600:
        return ReadingFailure(reason, f"Model service returned HTTP {status}", retry_delay=2.0)
    if status in (401, 403, 404):
        _LOGGER.error("Model credentials or model configuration rejected (HTTP %s)", status)
    return ReadingFailure(reason, f"Model call failed (HTTP {status})" if status else "Model call failed")


def _span_failure(span: Span, error_type: str) -> None:
    span.set_attribute("error.type", error_type)
    span.set_status(StatusCode.ERROR)


def _token_count(value: object) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _record_usage(span: Span, response: ModelResponse, requested_model: str) -> None:
    if not span.is_recording():
        return
    if response.model:
        span.set_attribute("gen_ai.response.model", response.model)
    usage = getattr(response, "usage", None)
    input_tokens = _token_count(getattr(usage, "prompt_tokens", None))
    output_tokens = _token_count(getattr(usage, "completion_tokens", None))
    for name, count in (("input", input_tokens), ("output", output_tokens)):
        if count is not None:
            span.set_attribute(f"gen_ai.usage.{name}_tokens", count)
    try:
        cost = response._hidden_params.get("response_cost")
        if cost is None and input_tokens is not None and output_tokens is not None:
            cost = completion_cost(completion_response=response, model=requested_model)
        if isinstance(cost, (int, float)) and not isinstance(cost, bool) and isfinite(cost) and cost >= 0:
            span.set_attribute("receiptlens.model.cost_usd", cost)
    except Exception:
        # Missing pricing must not change the receipt decision.
        _LOGGER.debug("No cost available for the model response")


class _ModelAdapter:
    _default_timeout: float

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        timeout: float | None = None,
        complete: Callable[..., object] = completion,
        tracer: Tracer | None = None,
    ) -> None:
        self.model = model
        self.timeout = self._default_timeout if timeout is None else timeout
        self._complete = complete
        self._adapter = dspy.JSONAdapter()
        self._tracer = _TRACER if tracer is None else tracer

    def _request(
        self,
        signature: type[dspy.Signature],
        inputs: dict[str, Any],
        *,
        kind: CallKind | Literal["category"],
        contract: type[BaseModel],
        schema_name: str,
        parse: Callable[[str], _Parsed],
        max_tokens: int,
        repair_hint: Callable[[ValidationError], str] | None = None,
        demos: Sequence[dict[str, Any]] = (),
    ) -> ModelReading[_Parsed]:
        messages = self._adapter.format(signature, demos=list(demos), inputs=inputs)
        schema = _response_schema(contract, schema_name)
        attempt = current_call_attempt()
        with self._tracer.start_as_current_span(
            "receiptlens.model_call",
            kind=SpanKind.CLIENT,
            attributes={
                "gen_ai.request.model": self.model,
                "receiptlens.model.call_kind": str(kind),
                "receiptlens.model.retry_index": attempt.retry_index,
                "receiptlens.model.repair_index": attempt.repair_index,
                "receiptlens.model.call_attempt": attempt.call_attempt,
            },
            record_exception=False,
            set_status_on_exception=False,
        ) as span:
            try:
                started = perf_counter_ns()
                try:
                    response = self._complete(
                        model=self.model, messages=messages, timeout=self.timeout,
                        max_tokens=max_tokens, num_retries=0, caching=False, fallbacks=[], stream=False,
                        response_format=schema,
                    )
                finally:
                    span.set_attribute("receiptlens.model.latency_ms", (perf_counter_ns() - started) / 1_000_000)
            except (APIError, TimeoutError, ConnectionError) as error:
                _span_failure(span, type(error).__name__)
                if type(status := getattr(error, "status_code", None)) is int:
                    span.set_attribute("http.response.status_code", status)
                return ModelReading(_provider_failure(error), model=self.model)
            except Exception as error:
                _span_failure(span, type(error).__name__)
                raise

            try:
                return self._read_response(response, span, parse, repair_hint)
            except Exception as error:
                _span_failure(span, type(error).__name__)
                raise

    def _read_response(
        self,
        response: object,
        span: Span,
        parse: Callable[[str], _Parsed],
        repair_hint: Callable[[ValidationError], str] | None,
    ) -> ModelReading[_Parsed]:
        if not isinstance(response, ModelResponse):
            _span_failure(span, "unexpected_response")
            return ModelReading(
                ReadingFailure(ReviewReason.EXTRACTION_FAILED, "Unexpected provider response type"), model=self.model,
            )
        _record_usage(span, response, self.model)
        choice = response.choices[0] if response.choices else None
        raw = choice.message.content if choice is not None else None
        provider_fields = (choice.message.provider_specific_fields or {}) if choice is not None else {}
        result: _Parsed | ReadingFailure
        if choice is not None and choice.finish_reason == "length":
            _span_failure(span, "truncated")
            result = ReadingFailure(ReviewReason.VALIDATION_FAILED, "Model output was truncated")
        elif choice is not None and (
            choice.finish_reason in ("content_filter", "guardrail_intervened")
            or provider_fields.get("refusal")
            or getattr(choice.message, "refusal", None)
        ):
            _span_failure(span, "refusal")
            result = ReadingFailure(ReviewReason.EXTRACTION_FAILED, "Model refused the request")
        else:
            try:
                result = parse(raw or "")
            except ValidationError as error:
                _span_failure(span, "validation_failed")
                result = ReadingFailure(
                    ReviewReason.VALIDATION_FAILED, "Invalid model output",
                    validation_errors=repair_hint(error) if repair_hint is not None else None,
                )
            else:
                span.set_status(StatusCode.OK)
        usage = getattr(response, "usage", None)
        return ModelReading(
            result, raw, response.model or self.model,
            getattr(usage, "prompt_tokens", None), getattr(usage, "completion_tokens", None),
        )


class LiteLLMReceiptExtractor(_ModelAdapter):
    _default_timeout = 20.0

    def __init__(self, model: str = DEFAULT_MODEL, *, demos: Sequence[dict[str, Any]] = (), **kwargs: Any) -> None:
        super().__init__(model, **kwargs)
        self._demos = tuple(demos)  # compiled few-shot examples, for the first read only

    def read(self, image: bytes, kind: CallKind, hint: str | None) -> ModelReading[ReceiptExtraction]:
        if image.startswith(b"\x89PNG\r\n\x1a\n"):
            mime_type = "image/png"
        elif image.startswith(b"\xff\xd8\xff"):
            mime_type = "image/jpeg"
        else:
            return ModelReading(ReadingFailure(ReviewReason.EXTRACTION_FAILED, "Expected a PNG or JPEG receipt image"))
        image_url = f"data:{mime_type};base64,{b64encode(image).decode('ascii')}"
        signature, hint_field = _PROMPTS[kind]
        inputs: dict[str, Any] = {"receipt_image": dspy.Image(image_url)}
        if hint_field is not None:
            inputs[hint_field] = hint
        return self._request(
            signature, inputs, kind=kind, contract=_ExtractionResponse, schema_name="receipt_extraction",
            parse=_parse_extraction, max_tokens=4096, repair_hint=_validation_hint,
            demos=self._demos if kind is CallKind.EXTRACT else (),
        )


class LiteLLMCategoryClassifier(_ModelAdapter):
    _default_timeout = 10.0

    def classify(self, item_names: tuple[str, ...]) -> ModelReading[CategorySuggestion]:
        return self._request(
            CategorySuggestionSignature, {"item_names": list(item_names)},
            kind="category", contract=CategorySuggestion, schema_name="category_suggestion",
            parse=CategorySuggestion.model_validate_json, max_tokens=1024,
        )
