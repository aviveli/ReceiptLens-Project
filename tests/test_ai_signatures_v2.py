import json
import unittest
from decimal import Decimal

try:
    import dspy
    from dspy.utils import DummyLM
    from dspy.utils.exceptions import AdapterParseError
except ImportError:  # pragma: no cover - dspy is an optional dependency
    dspy = None

if dspy is not None:
    from services.ai.contracts import ExpenseCategory
    from services.ai.signatures_v2 import (
        ArithmeticRetrySignature,
        CategorySuggestionSignature,
        FormatRepairSignature,
        ReceiptExtractionSignature,
    )

PIXEL = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
    "YPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)
EXTRACTION = {
    "line_items": [{"name": "Latte", "quantity": "1", "unit_price": "30000", "line_total": "30000"}],
    "date": "2026-12-20",
    "currency": "IDR",
    "subtotal": "30000",
    "tax": None,
    "service_charge": None,
    "discount": None,
    "total": "30000",
}


@unittest.skipIf(dspy is None, "requires services/ai/requirements-dspy.txt")
class SignaturesV2Tests(unittest.TestCase):
    def _predict(self, signature, answer, **inputs):
        adapter = dspy.JSONAdapter()
        with dspy.context(lm=DummyLM([answer], adapter=adapter), adapter=adapter):
            return dspy.Predict(signature)(**inputs)

    def test_extraction_is_parsed_into_the_contract_with_exact_decimals(self):
        for signature, extra in (
            (ReceiptExtractionSignature, {}),
            (ArithmeticRetrySignature, {"violated_constraints": "line totals sum to 80000; subtotal reads 85000"}),
            (FormatRepairSignature, {"validation_errors": "total: expected a decimal string"}),
        ):
            result = self._predict(
                signature, {"extraction": json.dumps(EXTRACTION)}, receipt_image=dspy.Image(PIXEL), **extra
            )
            self.assertEqual(result.extraction.total, Decimal("30000"))

    def test_json_number_amount_is_a_validation_failure(self):
        with self.assertRaises(AdapterParseError):
            self._predict(
                ReceiptExtractionSignature,
                {"extraction": json.dumps(dict(EXTRACTION, total=30000.5))},
                receipt_image=dspy.Image(PIXEL),
            )

    def test_category_outside_the_list_is_rejected(self):
        result = self._predict(CategorySuggestionSignature, {"category": "Groceries"}, item_names=["milk"])
        self.assertIs(result.category, ExpenseCategory.GROCERIES)
        with self.assertRaises(AdapterParseError):
            self._predict(CategorySuggestionSignature, {"category": "Travel"}, item_names=["taxi"])


if __name__ == "__main__":
    unittest.main()
