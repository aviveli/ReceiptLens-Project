import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import fetch_cord_v2
from scripts.run_cord_baseline import label_counts, score, tree_accuracy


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
