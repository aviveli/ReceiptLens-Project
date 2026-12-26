import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scripts.check_category_fallback import evaluate, kappa, load_cases


def response(content):
    return SimpleNamespace(
        model="gpt-6-luna",
        usage=SimpleNamespace(prompt_tokens=100, completion_tokens=10),
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
    )


class CategoryFallbackTests(unittest.TestCase):
    def test_kappa_corrects_for_chance_agreement(self):
        cases = [
            {"label_a": "Groceries", "label_b": "Groceries"},
            {"label_a": "Transport", "label_b": "Transport"},
            {"label_a": "Groceries", "label_b": "Transport"},
            {"label_a": "Transport", "label_b": "Transport"},
        ]
        self.assertAlmostEqual(kappa(cases), 0.5)

    def test_unknown_label_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cases.csv"
            path.write_text("case_id,items,label_a,label_b,adjudicated_label\nC1,tea,Food,,\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not a v1 category"):
                load_cases(path)

    def test_off_list_answer_is_invalid_and_only_item_names_are_sent(self):
        cases = [
            {"case_id": "C1", "items": "beras 5kg | telur", "adjudicated_label": "Groceries"},
            {"case_id": "C2", "items": "Grab ride", "adjudicated_label": "Transport"},
        ]
        complete = Mock(side_effect=[response('{"category": "Groceries"}'), response('{"category": "Travel"}')])
        with patch("sys.stderr", new_callable=io.StringIO):
            result = evaluate(cases, complete)
        self.assertEqual((result["correct"], result["invalid_output_count"]), (1, 1))
        sent = complete.call_args_list[0].kwargs
        self.assertEqual(sent["num_retries"], 0)
        self.assertTrue(sent["messages"][0]["content"].endswith("Line items:\n- beras 5kg\n- telur"))
