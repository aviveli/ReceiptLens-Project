import json
import unittest
from collections.abc import Mapping
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock, patch

from httpx import Request, Response
from litellm.types.utils import ModelResponse
from openai import InternalServerError
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind, StatusCode

from services.ai.contracts import CategorySource, DecisionOutcome, ExpenseCategory, ReviewReason
from services.ai.extraction import SecondReading
from services.ai.pipeline import process_receipt
from services.ai.vlm import LiteLLMCategoryClassifier, LiteLLMReceiptExtractor

IMAGE = b"\xff\xd8\xffsynthetic receipt image"
UPLOAD = datetime(2026, 12, 26, tzinfo=timezone.utc)
ITEM_NAME = "private item name"
MAP = {ITEM_NAME: ExpenseCategory.GROCERIES}


def extraction_payload(total: str = "10") -> str:
    return json.dumps({"extraction": {
        "date": "2026-12-26", "currency": "IDR", "total": total,
        "line_items": [{"name": ITEM_NAME, "line_total": "10"}],
    }})


def reply(
    content: str, *, model: str = "gpt-4o-mini", finish: str = "stop",
    usage: dict[str, int] | None = None, cost: float | None = None,
) -> ModelResponse:
    response = ModelResponse(
        model=model,
        choices=[{"message": {"content": content}, "finish_reason": finish}],
        usage=usage,
    )
    if cost is not None:
        response._hidden_params["response_cost"] = cost
    return response


class ModelTelemetryTests(unittest.TestCase):
    def setUp(self):
        self.exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(self.exporter))
        self.addCleanup(provider.shutdown)
        self.tracer = provider.get_tracer(__name__)

    def process(
        self, vision: Mock, *, category: Mock | None = None, image: bytes = IMAGE,
        item_map: Mapping[str, ExpenseCategory] = MAP,
    ):
        classifier = category if category is not None else Mock(side_effect=AssertionError("Unexpected category call"))
        return process_receipt(
            image, upload_time=UPLOAD, item_category_map=item_map, wait=Mock(), max_retries=2,
            baseline=Mock(read=Mock(return_value=SecondReading(total=Decimal("10")))),
            extractor=LiteLLMReceiptExtractor(model="openai/gpt-4o-mini", complete=vision, tracer=self.tracer),
            classifier=LiteLLMCategoryClassifier(model="openai/gpt-4.1-mini", complete=classifier, tracer=self.tracer),
        )

    def test_one_span_per_attempt_across_repair_retry_and_category_fallback(self):
        unsafe = "private provider body"
        usage = {"prompt_tokens": 300, "completion_tokens": 400}
        vision = Mock(side_effect=[
            TimeoutError(unsafe),
            reply("private malformed response", usage=usage, cost=0.003),
            reply(extraction_payload("9"), usage=usage, cost=0.005),
            reply(extraction_payload(), usage=usage, cost=0.004),
        ])
        error = InternalServerError(
            unsafe, response=Response(503, request=Request("POST", "https://example.invalid")), body=unsafe,
        )
        category = Mock(side_effect=[
            error,
            reply(
                '{"category":"Groceries"}', model="gpt-4.1-mini-snapshot",
                usage={"prompt_tokens": 0, "completion_tokens": 0}, cost=0.0,
            ),
        ])

        with self.tracer.start_as_current_span("receipt") as parent:
            result = self.process(vision, category=category, item_map={})

        self.assertEqual(result.decision.reasons, (ReviewReason.PASSED_AFTER_RETRY,))
        self.assertIs(result.categorization.assignment.source, CategorySource.LLM)
        self.assertEqual(result.readings.extraction.repair_count, 1)
        self.assertEqual(len(result.categorization.attempts), 2)
        spans = [span for span in self.exporter.get_finished_spans() if span.name != "receipt"]
        self.assertEqual(len(spans), vision.call_count + category.call_count)
        attrs = [span.attributes or {} for span in spans]
        self.assertEqual([
            (a["receiptlens.model.call_kind"], a["receiptlens.model.retry_index"],
             a["receiptlens.model.repair_index"], a["receiptlens.model.call_attempt"])
            for a in attrs
        ], [
            ("extract", 0, 0, 1), ("extract", 0, 0, 2), ("repair", 0, 1, 1),
            ("retry", 1, 0, 1), ("category", 0, 0, 1), ("category", 0, 0, 2),
        ])
        self.assertEqual([a.get("receiptlens.model.cost_usd") for a in attrs], [None, 0.003, 0.005, 0.004, None, 0.0])
        self.assertEqual([a.get("gen_ai.usage.input_tokens") for a in attrs], [None, 300, 300, 300, None, 0])
        self.assertEqual([a.get("gen_ai.usage.output_tokens") for a in attrs], [None, 400, 400, 400, None, 0])
        self.assertEqual([a.get("error.type") for a in attrs], [
            "TimeoutError", "validation_failed", None, None, "InternalServerError", None,
        ])
        self.assertEqual(attrs[4]["http.response.status_code"], 503)
        self.assertEqual(attrs[0]["gen_ai.request.model"], "openai/gpt-4o-mini")
        self.assertNotIn("gen_ai.response.model", attrs[0])
        self.assertEqual(attrs[-1]["gen_ai.request.model"], "openai/gpt-4.1-mini")
        self.assertEqual(attrs[-1]["gen_ai.response.model"], "gpt-4.1-mini-snapshot")
        for span, attributes in zip(spans, attrs, strict=True):
            self.assertIs(span.kind, SpanKind.CLIENT)
            assert span.parent is not None
            self.assertEqual(span.parent.span_id, parent.get_span_context().span_id)
            self.assertIs(span.status.status_code, StatusCode.ERROR if "error.type" in attributes else StatusCode.OK)
            self.assertIsNone(span.status.description)
            self.assertFalse(span.events)
            self.assertGreaterEqual(float(str(attributes["receiptlens.model.latency_ms"])), 0)
            for secret in (unsafe, ITEM_NAME, "private malformed response", "data:image", "validation_errors"):
                self.assertNotIn(secret, str(attributes))

    def test_priced_usage_and_unavailable_pricing_do_not_change_the_decision(self):
        usage = {"prompt_tokens": 300, "completion_tokens": 400}
        vision = Mock(return_value=reply(extraction_payload(), usage=usage))

        with patch("services.ai.vlm.perf_counter_ns", side_effect=[0, 2_500_000]):
            priced = self.process(vision)
        with patch("services.ai.vlm.completion_cost", side_effect=ValueError("Price not available")):
            unpriced = self.process(vision)
        no_usage = self.process(Mock(return_value=reply(extraction_payload())))

        self.assertEqual(priced.decision, unpriced.decision)
        self.assertEqual(priced.decision, no_usage.decision)
        self.assertIs(priced.decision.outcome, DecisionOutcome.AUTO_POSTED)
        first, second, third = (span.attributes or {} for span in self.exporter.get_finished_spans())
        self.assertAlmostEqual(float(str(first["receiptlens.model.cost_usd"])), 0.000285)
        self.assertEqual(first["receiptlens.model.latency_ms"], 2.5)
        self.assertEqual(second["gen_ai.usage.input_tokens"], 300)
        self.assertNotIn("receiptlens.model.cost_usd", second)
        self.assertNotIn("receiptlens.model.cost_usd", third)
        self.assertNotIn("gen_ai.usage.input_tokens", third)
        self.assertNotIn("gen_ai.usage.output_tokens", third)

    def test_format_repair_of_a_retry_retains_the_retry_index(self):
        vision = Mock(side_effect=[
            reply(extraction_payload("9")), reply("invalid JSON"), reply(extraction_payload()),
        ])

        result = self.process(vision)

        self.assertEqual(result.decision.reasons, (ReviewReason.PASSED_AFTER_RETRY,))
        self.assertEqual(result.decision.retry_count, 1)
        self.assertEqual(result.readings.extraction.repair_count, 1)
        spans = [span.attributes or {} for span in self.exporter.get_finished_spans()]
        self.assertEqual([
            (a["receiptlens.model.call_kind"], a["receiptlens.model.retry_index"], a["receiptlens.model.repair_index"])
            for a in spans
        ], [("extract", 0, 0), ("retry", 1, 0), ("repair", 1, 1)])

    def test_format_repair_alone_can_auto_post(self):
        vision = Mock(side_effect=[reply("invalid JSON"), reply(extraction_payload())])
        result = self.process(vision)

        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertEqual(result.decision.retry_count, 0)
        self.assertEqual(result.readings.extraction.repair_count, 1)
        failed, repaired = self.exporter.get_finished_spans()
        self.assertIs(failed.status.status_code, StatusCode.ERROR)
        self.assertIs(repaired.status.status_code, StatusCode.OK)

    def test_exhausted_timeouts_route_to_review_and_record_both_attempts(self):
        vision = Mock(side_effect=TimeoutError("private timeout details"))
        result = self.process(vision)

        self.assertEqual(result.decision.reasons, (ReviewReason.EXTRACTION_FAILED,))
        self.assertEqual(result.decision.error_message, "Model call timed out after 2 attempts")
        self.assertEqual(result.decision.retry_count, 0)
        self.assertEqual(vision.call_args_list[0], vision.call_args_list[1])
        attrs = [span.attributes or {} for span in self.exporter.get_finished_spans()]
        self.assertEqual([a["receiptlens.model.call_attempt"] for a in attrs], [1, 2])
        self.assertEqual([a["error.type"] for a in attrs], ["TimeoutError", "TimeoutError"])

    def test_truncation_and_refusal_keep_usage_but_do_not_trigger_recovery(self):
        for finish, error_type, reason in (
            ("length", "truncated", ReviewReason.VALIDATION_FAILED),
            ("content_filter", "refusal", ReviewReason.EXTRACTION_FAILED),
        ):
            with self.subTest(finish=finish):
                self.exporter.clear()
                vision = Mock(return_value=reply(
                    extraction_payload(), finish=finish,
                    usage={"prompt_tokens": 100, "completion_tokens": 50}, cost=0.001,
                ))
                result = self.process(vision)
                self.assertEqual(result.decision.reasons, (reason,))
                self.assertEqual(result.readings.extraction.repair_count, 0)
                span, = self.exporter.get_finished_spans()
                attributes = span.attributes or {}
                self.assertIs(span.status.status_code, StatusCode.ERROR)
                self.assertEqual(attributes["error.type"], error_type)
                self.assertEqual(attributes["gen_ai.usage.output_tokens"], 50)
                self.assertEqual(attributes["receiptlens.model.cost_usd"], 0.001)

    def test_unexpected_client_exception_propagates_without_recording_its_body(self):
        unsafe = "private exception body"
        vision = Mock(side_effect=RuntimeError(unsafe))
        with self.assertRaisesRegex(RuntimeError, unsafe):
            self.process(vision)

        span, = self.exporter.get_finished_spans()
        self.assertEqual((span.attributes or {})["error.type"], "RuntimeError")
        self.assertIs(span.status.status_code, StatusCode.ERROR)
        self.assertIsNone(span.status.description)
        self.assertFalse(span.events)
        self.assertNotIn(unsafe, str(span.attributes))

    def test_skips_provider_for_unsupported_image_and_category_for_blank_receipt(self):
        vision = Mock(return_value=reply('{"extraction":{"line_items":[]}}'))
        invalid = self.process(vision, image=b"not a supported image")
        self.assertEqual(invalid.decision.reasons, (ReviewReason.EXTRACTION_FAILED,))
        self.assertFalse(self.exporter.get_finished_spans())
        vision.assert_not_called()

        blank = self.process(vision)
        self.assertIn(ReviewReason.INCOMPLETE, blank.decision.reasons)
        self.assertIs(blank.categorization.assignment.source, CategorySource.NONE)
        span, = self.exporter.get_finished_spans()
        self.assertEqual((span.attributes or {})["receiptlens.model.call_kind"], "extract")
