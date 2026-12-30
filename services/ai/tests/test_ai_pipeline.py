import json
import subprocess
import sys
import unittest
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from importlib.util import find_spec
from typing import Any
from unittest.mock import Mock

from services.ai.categorization import categorize
from services.ai.contracts import (
    CategorySource,
    CategorySuggestion,
    DecisionOutcome,
    ExpenseCategory,
    GateStatus,
    ReceiptExtraction,
    ReviewReason,
)
from services.ai.extraction import ModelReading, ReadingFailure, SecondReading
from services.ai.gates import PostingSettings, evaluate
from services.ai.pipeline import process_receipt

if find_spec("dspy") is not None:
    from services.ai.vlm import LiteLLMCategoryClassifier
else:  # pragma: no cover - dspy is an optional dependency
    LiteLLMCategoryClassifier = None

UPLOAD = datetime(2026, 12, 26, 18, tzinfo=timezone.utc)  # December 27 in Jakarta.
IMAGE = b"receipt supplied to stub readers"
TABLE = {"latte": ExpenseCategory.FOOD_AND_DINING, "phone charger": ExpenseCategory.SHOPPING}
OCR = SecondReading(total=Decimal("88000"), date=date(2026, 12, 26))


def receipt(**overrides):
    fields = {
        "date": "2026-12-26",
        "currency": "IDR",
        "line_items": [{"name": "LATTE (L)", "line_total": "80000"}],
        "tax": "8000",
        "total": "88000",
    }
    return ReceiptExtraction.model_validate({**fields, **overrides})


def process(*answers, baseline=OCR, classifier=None, table=TABLE, max_retries=2, **options):
    extractor = Mock()
    extractor.read.side_effect = [ModelReading(answer) for answer in answers]
    return process_receipt(
        IMAGE, upload_time=UPLOAD, extractor=extractor, baseline=Mock(read=Mock(return_value=baseline)),
        classifier=classifier if classifier is not None else Mock(),
        item_category_map=table, max_retries=max_retries, **options,
    )


class PipelineTests(unittest.TestCase):
    def test_passes_all_gates_and_can_replay_the_same_decision_without_models(self):
        classifier = Mock()
        settings = PostingSettings()
        result = process(receipt(), classifier=classifier, settings=settings)
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertEqual(set(result.decision.gate_results.model_dump(exclude={"date"}).values()), {GateStatus.PASS})
        self.assertEqual(result.decision, evaluate(result.readings, settings, upload_time=UPLOAD))
        self.assertEqual(result, process(receipt(), classifier=classifier, settings=settings))
        self.assertIs(result.categorization.assignment.source, CategorySource.ITEM_TABLE)
        self.assertFalse(result.categorization.assignment.needs_confirmation)
        classifier.classify.assert_not_called()

    def test_reports_every_failed_gate_instead_of_stopping_at_the_first(self):
        result = process(
            receipt(date="2027-01-07", currency="USD", line_items=[{"name": " ", "line_total": "80000"}], total="85000"),
            baseline=SecondReading(conflicting_totals=(Decimal("85000"), Decimal("88000"))), max_retries=0,
        )
        self.assertIs(result.decision.outcome, DecisionOutcome.REVIEW)
        self.assertEqual(set(result.decision.gate_results.model_dump(exclude={"date"}).values()), {GateStatus.FAIL})
        self.assertEqual(result.decision.reasons, (
            ReviewReason.ARITHMETIC_FAILED, ReviewReason.INCOMPLETE,
            ReviewReason.AMOUNT_OVER_THRESHOLD, ReviewReason.SECOND_READER_MISMATCH,
        ))

    def test_missing_or_invalid_fields_remain_incomplete(self):
        for fields in (
            {"currency": "ZZZ"},
            {"total": None},
            {"total": "-1", "tax": None, "line_items": [{"name": "latte", "line_total": "-1"}]},
            {"line_items": []},
            {"line_items": [{"name": "latte"}]},
        ):
            with self.subTest(fields=fields):
                result = process(receipt(**fields), baseline=SecondReading())
                self.assertIn(ReviewReason.INCOMPLETE, result.decision.reasons)
                self.assertEqual(result.decision.retry_count, 0)

    def test_amount_threshold_allows_equality(self):
        settings = PostingSettings(amount_threshold_usd=Decimal("5"), currency_units_per_usd={"IDR": Decimal("17600")})
        self.assertIs(process(receipt(), settings=settings).decision.outcome, DecisionOutcome.AUTO_POSTED)
        stricter = replace(settings, amount_threshold_usd=Decimal("4.99"))
        self.assertEqual(
            process(receipt(), settings=stricter).decision.reasons, (ReviewReason.AMOUNT_OVER_THRESHOLD,),
        )
        usd = receipt(currency="USD", line_items=[{"name": "latte", "line_total": "5"}], total="5", tax=None)
        self.assertIs(process(usd, baseline=SecondReading(), settings=settings).decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertEqual(
            process(usd, baseline=SecondReading(), settings=stricter).decision.reasons, (ReviewReason.AMOUNT_OVER_THRESHOLD,),
        )

    def test_skips_the_amount_limit_only_if_neither_reader_finds_currency(self):
        extraction = receipt(currency=None, total="4400000", tax=None, line_items=[{"name": "latte", "line_total": "4400000"}])
        amount_only = SecondReading(total=Decimal("4400000"))
        result = process(extraction, baseline=amount_only)
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertIs(result.decision.gate_results.amount, GateStatus.NOT_APPLICABLE)
        self.assertEqual(result.readings.extraction.final, extraction)
        result = process(extraction, baseline=replace(amount_only, currency="IDR"))
        self.assertEqual(result.decision.reasons, (ReviewReason.AMOUNT_OVER_THRESHOLD,))

    def test_reviews_currency_disagreement_and_cannot_apply_a_missing_rate(self):
        result = process(receipt(), baseline=replace(OCR, currency="USD"))
        self.assertEqual(result.decision.reasons, (ReviewReason.SECOND_READER_MISMATCH,))
        result = process(receipt(currency="EUR"), baseline=replace(OCR, currency="EUR"))
        self.assertEqual(result.decision.reasons, (ReviewReason.AMOUNT_OVER_THRESHOLD,))

    def test_conflicting_ocr_totals_block_but_an_absent_or_single_different_total_does_not(self):
        for reading in (SecondReading(), SecondReading(ocr_error="TimeoutExpired"), SecondReading(date=date(2026, 12, 25)),
                        SecondReading(total=Decimal("87000")), SecondReading(total=Decimal("87000"), currency="IDR")):
            with self.subTest(reading=reading):
                result = process(receipt(), baseline=reading)
                self.assertIs(result.decision.gate_results.second_reader, GateStatus.NOT_APPLICABLE)
                self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        conflict = SecondReading(conflicting_totals=(Decimal("88000"), Decimal("96000")))
        result = process(receipt(), baseline=conflict)
        self.assertEqual(result.decision.reasons, (ReviewReason.SECOND_READER_MISMATCH,))
        self.assertEqual(result.readings.second_reader, conflict)

    def test_missing_future_or_disagreeing_dates_do_not_block_posting(self):
        for printed_date in (None, "2031-05-20", "2026-12-25"):
            with self.subTest(date=printed_date):
                extraction = receipt(date=printed_date)
                result = process(extraction)
                self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
                self.assertIs(result.decision.gate_results.date, GateStatus.NOT_APPLICABLE)
                self.assertEqual(result.readings.extraction.final, extraction)

    def test_retry_promotion_would_post_a_false_fix_so_it_stays_off_by_default(self):
        first = receipt(total="85000")
        genuine = process(first, receipt())
        self.assertEqual(genuine.decision.reasons, (ReviewReason.PASSED_AFTER_RETRY,))
        self.assertIs(genuine.decision.gate_results.second_reader, GateStatus.PASS)
        promoted = PostingSettings(retry_promotion_enabled=True)
        self.assertIs(process(first, receipt(), settings=promoted).decision.outcome, DecisionOutcome.AUTO_POSTED)

        # ADR-0009: a single different OCR total no longer blocks, so only the default setting stops this false fix.
        wrong = receipt(total="85000", tax="5000")
        self.assertEqual(process(first, wrong).decision.reasons, (ReviewReason.PASSED_AFTER_RETRY,))
        false_fix = process(first, wrong, settings=promoted)
        self.assertIs(false_fix.decision.gate_results.arithmetic, GateStatus.PASS)
        self.assertIs(false_fix.decision.gate_results.second_reader, GateStatus.NOT_APPLICABLE)
        self.assertIs(false_fix.decision.outcome, DecisionOutcome.AUTO_POSTED)

    def test_invalid_settings_cannot_enable_promotion_or_select_host_zone(self):
        invalid: tuple[dict[str, Any], ...] = (
            {"retry_promotion_enabled": "false"},
            {"evaluation_zone": None},
            {"currency_units_per_usd": {"IDR": Decimal(0)}},
        )
        for settings in invalid:
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                PostingSettings(**settings)

    def test_failed_extraction_routes_to_review_but_failed_retry_uses_last_valid(self):
        classifier = Mock()
        failure = ReadingFailure(ReviewReason.VALIDATION_FAILED, "Invalid model output")
        result = process(failure, classifier=classifier)
        self.assertEqual(result.decision.reasons, (ReviewReason.VALIDATION_FAILED,))
        self.assertEqual(result.decision.error_message, "Invalid model output")
        self.assertEqual(set(result.decision.gate_results.model_dump().values()), {GateStatus.NOT_APPLICABLE})
        self.assertEqual(result.readings.second_reader, OCR)
        self.assertEqual(result.categorization.assignment.category, "UNCATEGORIZED")
        classifier.classify.assert_not_called()

        result = process(receipt(total="85000"), failure)
        self.assertEqual(result.decision.reasons, (ReviewReason.ARITHMETIC_FAILED,))
        self.assertEqual(result.decision.retry_count, 1)

    def test_arithmetic_failure_goes_straight_to_review_by_default(self):
        extractor = Mock(read=Mock(return_value=ModelReading(receipt(total="85000"))))
        result = process_receipt(
            IMAGE, upload_time=UPLOAD, extractor=extractor, baseline=Mock(read=Mock(return_value=SecondReading())),
            classifier=Mock(), item_category_map=TABLE,
        )
        self.assertEqual(result.decision.reasons, (ReviewReason.ARITHMETIC_FAILED,))
        self.assertEqual(result.decision.retry_count, 0)
        extractor.read.assert_called_once()

    def test_exhausted_arithmetic_retries_route_the_last_reading_to_review(self):
        first, last = receipt(total="85000"), receipt(total="87000")
        result = process(first, receipt(total="86000"), last, baseline=SecondReading(total=last.total))

        self.assertIs(result.decision.outcome, DecisionOutcome.REVIEW)
        self.assertEqual(result.decision.reasons, (ReviewReason.ARITHMETIC_FAILED,))
        self.assertEqual(result.decision.retry_count, 2)
        self.assertIs(result.readings.extraction.original, first)
        self.assertIs(result.readings.extraction.final, last)

    def test_domain_pipeline_imports_without_model_or_telemetry_sdks(self):
        program = """
import sys

class BlockSDKImports:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'dspy', 'litellm', 'openai', 'opentelemetry'}:
            raise AssertionError(f'Domain imports {fullname}')

sys.meta_path.insert(0, BlockSDKImports())
from services.ai.pipeline import process_receipt
from services.ai.ocr import TesseractReader
"""
        result = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)


class CategorizationTests(unittest.TestCase):
    def test_normalizes_names_and_uses_matched_spend_then_category_order(self):
        classifier = Mock()
        items = [
            {"name": "2x LATTE (L)!", "line_total": "30000"},
            {"name": "latte", "line_total": "30000"},
            {"name": "PHONE-CHARGER", "line_total": "90000"},
            {"name": "unmapped", "line_total": "999999"},
        ]
        result = categorize(receipt(line_items=items), TABLE, classifier)
        self.assertIs(result.assignment.category, ExpenseCategory.SHOPPING)
        items[2]["line_total"] = "60000"
        result = categorize(receipt(line_items=items[::-1]), TABLE, classifier)
        self.assertIs(result.assignment.category, ExpenseCategory.FOOD_AND_DINING)
        classifier.classify.assert_not_called()

    def test_attached_quantities_still_use_the_map(self):
        classifier = Mock()
        for name in ("2xLATTE", "2\u00d7LATTE", "LATTE\u00d72"):
            with self.subTest(name=name):
                result = categorize(receipt(line_items=[{"name": name, "line_total": "80000"}]), TABLE, classifier)
                self.assertIs(result.assignment.category, ExpenseCategory.FOOD_AND_DINING)
        classifier.classify.assert_not_called()

    def test_invalid_mapping_does_not_send_item_names_to_a_model(self):
        classifier = Mock()
        table: Any = {"latte": "Travel"}
        with self.assertLogs("services.ai.categorization", level="WARNING"):
            result = process(receipt(), classifier=classifier, table=table)
        self.assertEqual(result.categorization.assignment.category, "UNCATEGORIZED")
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        classifier.classify.assert_not_called()

    def test_no_match_uses_only_printed_item_names_and_flags_confirmation(self):
        classifier = Mock()
        classifier.classify.return_value = ModelReading(CategorySuggestion(category=ExpenseCategory.GROCERIES))
        miss = receipt(line_items=[{"name": "Beras 5kg", "line_total": "80000"}])
        result = process(miss, classifier=classifier)
        classifier.classify.assert_called_once_with(("Beras 5kg",))
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertIs(result.categorization.assignment.source, CategorySource.LLM)
        self.assertTrue(result.categorization.assignment.needs_confirmation)

    def test_bags_and_fees_never_outweigh_other_items(self):
        classifier = Mock()
        table = {**TABLE, "plastic bag": ExpenseCategory.BAGS, "take away charge": ExpenseCategory.FEES}
        items = [{"name": "LATTE", "line_total": "20000"}, {"name": "Plastic Bag", "line_total": "90000"}]
        result = categorize(receipt(line_items=items), table, classifier)
        self.assertIs(result.assignment.category, ExpenseCategory.FOOD_AND_DINING)
        classifier.classify.assert_not_called()

    def test_unmapped_items_beside_a_bag_go_to_the_model_without_the_bag(self):
        classifier = Mock()
        classifier.classify.return_value = ModelReading(CategorySuggestion(category=ExpenseCategory.FOOD_AND_DINING))
        table = {"plastik 25": ExpenseCategory.BAGS}
        items = [{"name": "Vandoolen", "line_total": "30000"}, {"name": "PLASTIK 25", "line_total": "500"}]
        result = categorize(receipt(line_items=items), table, classifier)
        classifier.classify.assert_called_once_with(("Vandoolen",))
        self.assertIs(result.assignment.source, CategorySource.LLM)
        self.assertTrue(result.assignment.needs_confirmation)

    def test_only_bags_and_fees_decide_by_spend_then_list_order(self):
        classifier = Mock()
        table = {"plastic bag": ExpenseCategory.BAGS, "take away charge": ExpenseCategory.FEES}
        items = [{"name": "plastic bag", "line_total": "1000"}, {"name": "take away charge", "line_total": "1000"}]
        result = categorize(receipt(line_items=items), table, classifier)
        self.assertIs(result.assignment.category, ExpenseCategory.BAGS)  # tie: Bags comes first in v2
        self.assertIs(result.assignment.source, CategorySource.ITEM_TABLE)
        classifier.classify.assert_not_called()

    def test_exhausted_category_transport_calls_do_not_block_posting(self):
        classifier = Mock()
        timeout = ReadingFailure(ReviewReason.EXTRACTION_FAILED, "Model call timed out", retry_delay=2.0)
        classifier.classify.return_value = ModelReading(timeout)
        wait = Mock()
        result = process(receipt(), classifier=classifier, table={}, wait=wait)
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertEqual(result.categorization.assignment.category, "UNCATEGORIZED")
        self.assertIs(result.categorization.assignment.source, CategorySource.NONE)
        self.assertTrue(result.categorization.assignment.needs_confirmation)
        self.assertEqual(len(result.categorization.attempts), 2)
        wait.assert_called_once_with(2.0)


@unittest.skipIf(LiteLLMCategoryClassifier is None, "requires services/ai/requirements-dspy.txt")
class CategoryAdapterTests(unittest.TestCase):
    def test_sends_text_and_fixed_enum_and_rejects_out_of_list_output_without_retry(self):
        from litellm.types.utils import ModelResponse

        assert LiteLLMCategoryClassifier is not None
        raw = '{"category":"Travel"}'
        complete = Mock(return_value=ModelResponse(
            model="stub/snapshot",
            choices=[{"message": {"content": raw}, "finish_reason": "stop"}],
            usage={"prompt_tokens": 50, "completion_tokens": 10},
        ))
        classifier = LiteLLMCategoryClassifier(complete=complete)
        result = process(receipt(), classifier=classifier, table={})
        complete.assert_called_once()
        kwargs = complete.call_args.kwargs
        self.assertEqual(kwargs["timeout"], 10)
        self.assertEqual(kwargs["num_retries"], 0)
        messages = json.dumps(kwargs["messages"])
        self.assertIn("LATTE (L)", messages)
        self.assertNotIn("image_url", messages)
        self.assertNotIn("88000", messages)
        self.assertNotIn("2026-12-26", messages)
        schema = json.dumps(kwargs["response_format"])
        for category in ExpenseCategory:
            self.assertIn(json.dumps(category.value), schema)

        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertEqual(result.categorization.assignment.category, "UNCATEGORIZED")
        reading = result.categorization.attempts[0]
        self.assertEqual((reading.raw_response, reading.output_tokens), (raw, 10))
        self.assertIsInstance(reading.result, ReadingFailure)

    def test_accepts_a_valid_fallback_from_the_configured_text_model(self):
        from litellm.types.utils import ModelResponse

        assert LiteLLMCategoryClassifier is not None
        complete = Mock(return_value=ModelResponse(
            model="stub/snapshot",
            choices=[{"message": {"content": '{"category":"Groceries"}'}, "finish_reason": "stop"}],
        ))
        classifier = LiteLLMCategoryClassifier(model="stub/configured", complete=complete)
        result = process(receipt(), classifier=classifier, table={})
        self.assertIs(result.categorization.assignment.category, ExpenseCategory.GROCERIES)
        self.assertIs(result.categorization.assignment.source, CategorySource.LLM)
        self.assertTrue(result.categorization.assignment.needs_confirmation)
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertEqual(complete.call_args.kwargs["model"], "stub/configured")

    def test_unexpected_gateway_object_does_not_block_posting(self):
        assert LiteLLMCategoryClassifier is not None
        complete = Mock(return_value=object())
        result = process(receipt(), classifier=LiteLLMCategoryClassifier(complete=complete), table={})
        self.assertEqual(result.categorization.assignment.category, "UNCATEGORIZED")
        self.assertIs(result.decision.outcome, DecisionOutcome.AUTO_POSTED)
        complete.assert_called_once()
