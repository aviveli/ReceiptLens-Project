import unittest
from datetime import date
from decimal import Decimal

from pydantic import ValidationError

from services.ai.contracts import (
    CategoryAssignment,
    CategorySuggestion,
    Decision,
    DecisionOutcome,
    ExpenseCategory,
    GateStatus,
    ReceiptExtraction,
    ReviewReason,
)

PASSING_GATES = {
    "arithmetic": "pass",
    "completeness": "pass",
    "date": "pass",
    "amount": "pass",
    "second_reader": "not_applicable",
}


class ReceiptExtractionTests(unittest.TestCase):
    def test_amounts_round_trip_exactly_and_absence_is_not_zero(self):
        receipt = ReceiptExtraction.model_validate_json(
            """{
                "date": "2026-12-26",
                "currency": "IDR",
                "line_items": [{"name": "tea", "quantity": "0.125", "line_total": 0}],
                "tax": "0.00",
                "service_charge": null,
                "total": "9007199254740993.1234567890123456789"
            }"""
        )
        self.assertEqual(receipt.date, date(2026, 12, 26))
        self.assertIsInstance(receipt.tax, Decimal)
        self.assertEqual(receipt.tax, Decimal("0.00"))
        self.assertIsNone(receipt.service_charge)
        self.assertIsNone(receipt.discount)
        self.assertEqual(receipt.total, Decimal("9007199254740993.1234567890123456789"))
        self.assertEqual(receipt.line_items[0].quantity, Decimal("0.125"))
        self.assertIsInstance(receipt.line_items[0].line_total, Decimal)
        self.assertEqual(receipt.line_items[0].line_total, Decimal(0))
        self.assertIsNone(receipt.line_items[0].unit_price)
        self.assertEqual(ReceiptExtraction.model_validate_json(receipt.model_dump_json()), receipt)

    def test_incomplete_but_well_formed_receipt_is_valid(self):
        receipt = ReceiptExtraction.model_validate({"line_items": [{"name": "tea"}]})
        self.assertIsNone(receipt.date)
        self.assertIsNone(receipt.currency)
        self.assertIsNone(receipt.total)
        self.assertIsNone(receipt.line_items[0].line_total)

    def test_malformed_extractions_are_rejected(self):
        for payload in (
            '{}',
            '{"line_items":[],"total":0.1}',
            '{"line_items":[{"unit_price":false}]}',
            '{"line_items":[],"total":"NaN"}',
            '{"line_items":[],"total":"1.234,56"}',
            '{"line_items":[],"date":"2026-02-30"}',
            '{"line_items":[],"date":0}',
            '{"line_items":[],"confidence":0.99}',
        ):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                ReceiptExtraction.model_validate_json(payload)


class CategoryContractTests(unittest.TestCase):
    def test_model_can_suggest_a_v1_category_but_not_the_fallback(self):
        suggestion = CategorySuggestion.model_validate({"category": "Other"})
        self.assertIs(suggestion.category, ExpenseCategory.OTHER)
        for category in ("Travel", "UNCATEGORIZED"):
            with self.subTest(category=category), self.assertRaises(ValidationError):
                CategorySuggestion.model_validate({"category": category})

    def test_assignment_source_controls_confirmation_and_fallback(self):
        for category, source, expected in (
            ("Groceries", "item_table", False),
            ("Groceries", "llm", True),
            ("UNCATEGORIZED", "none", True),
        ):
            with self.subTest(category=category, source=source):
                result = CategoryAssignment.model_validate({"category": category, "source": source})
                self.assertIs(result.needs_confirmation, expected)
        for category, source in (("Groceries", "none"), ("UNCATEGORIZED", "llm")):
            with self.subTest(category=category, source=source), self.assertRaises(ValidationError):
                CategoryAssignment.model_validate({"category": category, "source": source})


class DecisionContractTests(unittest.TestCase):
    def test_auto_post_allows_a_missing_second_reading_but_not_a_failed_gate(self):
        data = {"outcome": "auto_posted", "gate_results": PASSING_GATES, "retry_count": 0}
        decision = Decision.model_validate(data)
        self.assertIs(decision.outcome, DecisionOutcome.AUTO_POSTED)
        self.assertIs(decision.gate_results.second_reader, GateStatus.NOT_APPLICABLE)

        with self.assertRaises(ValidationError):
            Decision.model_validate({
                **data,
                "gate_results": {**PASSING_GATES, "second_reader": "fail"},
                "reasons": ["second_reader_mismatch"],
            })

    def test_review_reasons_include_every_failed_gate(self):
        data = {
            "outcome": "review",
            "gate_results": {**PASSING_GATES, "completeness": "fail", "date": "fail"},
            "retry_count": 0,
        }
        decision = Decision.model_validate({**data, "reasons": ["incomplete", "future_date"]})
        self.assertEqual(decision.reasons, (ReviewReason.INCOMPLETE, ReviewReason.FUTURE_DATE))
        with self.assertRaises(ValidationError):
            Decision.model_validate({**data, "reasons": ["incomplete"]})

    def test_extraction_failure_can_be_recorded_before_any_gate_runs(self):
        decision = Decision.model_validate({
            "outcome": "review",
            "gate_results": dict.fromkeys(PASSING_GATES, "not_applicable"),
            "retry_count": 0,
            "reasons": ["extraction_failed"],
            "error_message": "Model call timed out",
        })
        self.assertEqual(decision.reasons, (ReviewReason.EXTRACTION_FAILED,))
        self.assertEqual(decision.error_message, "Model call timed out")
