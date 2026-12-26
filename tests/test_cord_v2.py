import hashlib
import io
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scripts import fetch_cord_v2
from scripts.compare_cord_models import amount, evaluate, recommend
from scripts.run_cord_baseline import label_counts, score, tree_accuracy

HAS_JSONSCHEMA = find_spec("jsonschema") is not None


class FetchTests(unittest.TestCase):
    def test_verified_file_is_reused_without_network(self):
        content = b"verified payload"
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(fetch_cord_v2, "SHA256", hashlib.sha256(content).hexdigest()),
            patch.object(fetch_cord_v2, "urlopen", side_effect=[io.BytesIO(content)]) as download,
        ):
            path = fetch_cord_v2.fetch(Path(directory))
            self.assertEqual(path.read_bytes(), content)
            self.assertEqual(fetch_cord_v2.fetch(Path(directory)), path)
            download.assert_called_once()

    def test_checksum_failure_does_not_publish_a_download(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(fetch_cord_v2, "urlopen", return_value=io.BytesIO(b"wrong data")),
        ):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                fetch_cord_v2.fetch(Path(directory))
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_corrupt_cached_file_fails_without_network(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(fetch_cord_v2, "urlopen") as download:
            (Path(directory) / fetch_cord_v2.FILENAME).write_bytes(b"corrupt cache")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                fetch_cord_v2.fetch(Path(directory))
            download.assert_not_called()


class ScoringTests(unittest.TestCase):
    def test_duplicate_items_count_as_separate_fields_but_one_labeled_receipt(self):
        truth = {"menu": [{"nm": "tea"}, {"nm": "tea"}], "total": {"total_price": "5"}}
        pred = {"menu": {"nm": " tea "}, "total": {"total_price": "6"}}
        self.assertEqual(score(pred, truth), {"tp": 1, "fp": 1, "fn": 2})
        self.assertEqual(label_counts([truth]), {"menu.nm": 1, "total.total_price": 1})

    def test_tree_accuracy_charges_character_edits_against_truth_tree_size(self):
        self.assertAlmostEqual(tree_accuracy({"nm": "coat"}, {"nm": "cat"}), 0.75)


class ModelComparisonTests(unittest.TestCase):
    def test_cord_totals_compare_across_grouping_and_decimal_formats(self):
        self.assertEqual(amount("Rp 59.400"), amount("59,400"))
        self.assertEqual(amount("70 000,00"), amount("70000.00"))
        self.assertEqual(amount("1.234,56"), amount("1,234.56"))
        self.assertNotEqual(amount("85,000"), amount("85.00"))
        self.assertIsNone(amount("12.34.56"))

    @unittest.skipUnless(HAS_JSONSCHEMA, "Install the model selection requirements")
    def test_candidate_counts_invalid_output_and_ignores_unlabeled_paths(self):
        truth = {"menu": {"nm": "tea"}, "total": {"total_price": "5,000"}}
        with patch("sys.stderr", new_callable=io.StringIO):
            usage = SimpleNamespace(prompt_tokens=100, completion_tokens=20)
            responses = [
                '{"menu":[{"nm":"tea","cnt":"1","unitprice":null,"price":null}],'
                '"sub_total":{"subtotal_price":null,"tax_price":null,"service_price":null,"discount_price":null},'
                '"total":{"total_price":"5,000"}}',
                '{"total":{"total_price":"5,000"}}',
            ]
            complete = Mock(side_effect=[
                SimpleNamespace(usage=usage, model="received-model",
                                choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
                for content in responses
            ])
            result = evaluate("luna", [(0, b"png", truth), (5, b"png", truth)], complete)
        self.assertEqual(result["exact_total_matches"], 1)
        self.assertEqual(result["exact_total_denominator"], 2)
        self.assertEqual(result["invalid_output_count"], 1)
        self.assertAlmostEqual(result["field_micro_f1_attempted"], 2 / 3)
        self.assertAlmostEqual(result["mean_estimated_cost_usd"], 0.00002)
        self.assertTrue(result["eligible"])
        self.assertEqual(complete.call_args.kwargs["num_retries"], 0)

    @unittest.skipUnless(HAS_JSONSCHEMA, "Install the model selection requirements")
    def test_authentication_failure_stops_provider_and_blocks_recommendation(self):
        truth = {"total": {"total_price": "5000"}}
        failed = RuntimeError("credential details must stay out of reports")
        failed.status_code = 401
        complete = Mock(side_effect=failed)
        with patch("sys.stderr", new_callable=io.StringIO):
            result = evaluate("haiku", [(0, b"png", truth), (5, b"png", truth)], complete)
        complete.assert_called_once()
        self.assertEqual(result["exact_total_denominator"], 2)
        self.assertIsNone(result["mean_estimated_cost_usd"])
        self.assertNotIn("credential details", repr(result))
        self.assertIsNone(recommend({"haiku": result, "luna": {"eligible": True}}))

    def test_recommendation_uses_cost_only_within_one_match_of_best(self):
        results = {
            name: {"eligible": True, "exact_total_matches": matches, "mean_estimated_cost_usd": cost}
            for name, matches, cost in (("gemini", 20, 0.002), ("luna", 19, 0.001), ("haiku", 18, 0.0005))
        }
        self.assertEqual(recommend(results), "luna")
