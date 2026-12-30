import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from eval.judge import judge
from eval.judge.make_forms import sample


class JudgeTests(unittest.TestCase):
    def test_separates_wrong_acceptance_from_wrong_rejection(self):
        human = {"1": "Groceries", "2": "Food & Dining", "3": "Food & Dining", "4": "Shopping"}
        verdicts = {"1": "Food & Dining", "2": "Groceries", "3": "Food & Dining", "4": "Shopping"}
        pipeline = {"1": "Food & Dining", "2": "Food & Dining", "3": "Food & Dining", "4": "Groceries"}
        result = judge.measure(human, verdicts, pipeline)
        self.assertEqual((result["category_agreement"]["count"], result["items"]), (2, 4))
        self.assertEqual((result["wrong_category_accepted"]["count"], result["wrong_category_accepted"]["n"]), (1, 2))
        self.assertEqual((result["right_category_rejected"]["count"], result["right_category_rejected"]["n"]), (1, 2))
        self.assertEqual(result["per_class_missed"]["Groceries"]["count"], 1)

    def test_rubric_shows_only_category_rules_and_no_calibration_receipt(self):
        text = judge.rubric_text()
        self.assertIn("C9", text)
        self.assertNotIn("Every extracted amount", text)
        examples = [int(line.split("|")[2]) for line in text.split("Examples")[1].splitlines() if line.startswith("|")]
        self.assertTrue(examples)
        self.assertFalse(set(examples) & set(sample()["round2"]))

    @patch.object(judge, "_image", return_value="data:image/jpeg;base64,AAAA")
    def test_judge_never_receives_the_pipeline_category(self, _):
        predict = Mock(return_value=SimpleNamespace(category="Groceries", reason="C8"))
        self.assertEqual(judge.judge_rows(["7"], predict, "rules"), {"7": {"category": "Groceries", "reason": "C8"}})
        self.assertEqual(set(predict.call_args.kwargs), {"rubric", "receipt"})

    def test_settled_labels_use_agreement_or_the_recorded_settlement(self):
        labels = judge.settled_labels()
        self.assertEqual((labels["43"], labels["20"]), ("Groceries", "Food & Dining"))
