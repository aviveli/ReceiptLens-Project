"""DSPy and LiteLLM adapters for vision extraction and text-only categorization."""

import logging
from base64 import b64encode
from collections.abc import Callable
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import isfinite
from typing import Any, TypeVar

import dspy
from litellm import completion
from litellm.types.utils import ModelResponse
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, ConfigDict, ValidationError

from services.ai.contracts import CategorySuggestion, LineItem, ReceiptExtraction, ReviewReason
from services.ai.extraction import CallKind, ModelReading, ReadingFailure
from services.ai.signatures_v2 import (
    ArithmeticRetrySignature,
    CategorySuggestionSignature,
    FormatRepairSignature,
    ReceiptExtractionSignature,
)

DEFAULT_MODEL = "openai/gpt-6-luna"
_LOGGER = logging.getLogger(__name__)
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


class _ModelAdapter:
    _default_timeout: float

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        timeout: float | None = None,
        complete: Callable[..., object] = completion,
    ) -> None:
        self.model = model
        self.timeout = self._default_timeout if timeout is None else timeout
        self._complete = complete
        self._adapter = dspy.JSONAdapter()

    def _request(
        self,
        signature: type[dspy.Signature],
        inputs: dict[str, Any],
        *,
        contract: type[BaseModel],
        schema_name: str,
        parse: Callable[[str], _Parsed],
        max_tokens: int,
        repair_hint: Callable[[ValidationError], str] | None = None,
    ) -> ModelReading[_Parsed]:
        messages = self._adapter.format(signature, demos=[], inputs=inputs)
        try:
            response = self._complete(
                model=self.model, messages=messages, timeout=self.timeout,
                max_tokens=max_tokens, num_retries=0, caching=False, fallbacks=[], stream=False,
                response_format=_response_schema(contract, schema_name),
            )
        except (APIError, TimeoutError, ConnectionError) as error:
            return ModelReading(_provider_failure(error), model=self.model)

        if not isinstance(response, ModelResponse):
            return ModelReading(
                ReadingFailure(ReviewReason.EXTRACTION_FAILED, "Unexpected provider response type"), model=self.model,
            )
        choice = response.choices[0] if response.choices else None
        raw = choice.message.content if choice is not None else None
        provider_fields = (choice.message.provider_specific_fields or {}) if choice is not None else {}
        result: _Parsed | ReadingFailure
        if choice is not None and choice.finish_reason == "length":
            result = ReadingFailure(ReviewReason.VALIDATION_FAILED, "Model output was truncated")
        elif choice is not None and (
            choice.finish_reason in ("content_filter", "guardrail_intervened")
            or provider_fields.get("refusal")
            or getattr(choice.message, "refusal", None)
        ):
            result = ReadingFailure(ReviewReason.EXTRACTION_FAILED, "Model refused the request")
        else:
            try:
                result = parse(raw or "")
            except ValidationError as error:
                result = ReadingFailure(
                    ReviewReason.VALIDATION_FAILED, "Invalid model output",
                    validation_errors=repair_hint(error) if repair_hint is not None else None,
                )
        usage = getattr(response, "usage", None)
        return ModelReading(
            result, raw, response.model or self.model,
            getattr(usage, "prompt_tokens", None), getattr(usage, "completion_tokens", None),
        )


class LiteLLMReceiptExtractor(_ModelAdapter):
    _default_timeout = 20.0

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
            signature, inputs, contract=_ExtractionResponse, schema_name="receipt_extraction",
            parse=_parse_extraction, max_tokens=4096, repair_hint=_validation_hint,
        )


class LiteLLMCategoryClassifier(_ModelAdapter):
    _default_timeout = 10.0

    def classify(self, item_names: tuple[str, ...]) -> ModelReading[CategorySuggestion]:
        return self._request(
            CategorySuggestionSignature, {"item_names": list(item_names)},
            contract=CategorySuggestion, schema_name="category_suggestion",
            parse=CategorySuggestion.model_validate_json, max_tokens=1024,
        )
