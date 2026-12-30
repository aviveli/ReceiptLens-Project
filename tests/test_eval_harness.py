import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock

from eval.harness.cord import Gold, GoldItem, Row, gold_from_parse, parse_amount
from eval.harness.run import PromptRecorder, RunConfig, baseline_record, new_run_dir, pipeline_record, summarize, write_run
from eval.harness.scoring import DateCurrencyLabel, load_date_currency, score_extraction
from eval.harness.stats import paired_bootstrap_diff, percentile, verdict, wilson
from services.ai.contracts import ReceiptExtraction
from services.ai.extraction import ModelReading, SecondReading
from services.ai.gates import PostingSettings

UPLOAD = datetime(2026, 12, 30, 5, tzinfo=timezone.utc)
GOLD = Gold({"tax": Decimal("8000"), "total": Decimal("88000")}, (GoldItem("latte", Decimal("80000")),))


def extraction(**overrides):
    fields = {
        "date": "2026-12-26", "currency": "IDR", "line_items": [{"name": "Latte", "line_total": "80000"}],
        "tax": "8000", "total": "88000",
    }
    return ReceiptExtraction.model_validate({**fields, **overrides})


class Spans:
    def __init__(self, *batches):
        self.batches = list(batches)

    def drain(self):
        return self.batches.pop(0) if self.batches else []


class AmountAndGoldTests(unittest.TestCase):
    def test_parses_printed_idr_amounts(self):
        cases = {
            "60.000": "60000", "Rp 60,000": "60000", "Rp. 1.250.000": "1250000", "60.000,00": "60000.00",
            "-5.000": "-5000", "39000": "39000", "12,50": "12.50",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_amount(text), Decimal(expected))

    def test_ambiguous_or_non_numeric_amounts_are_unscorable(self):
        for text in ("60.00.0", "abc", "", None, ["1"], "1.2345"):
            with self.subTest(text=text):
                self.assertIsNone(parse_amount(text))

    def test_maps_cord_labels_and_keeps_missing_labels_unscorable(self):
        gold = gold_from_parse({
            "menu": {"nm": "Kopi  Susu", "price": "25.000"},
            "sub_total": {"subtotal_price": "25.000", "tax_price": ["2.500", "1.000"]},
            "total": {"total_price": "Rp 27.500"},
        })
        self.assertEqual(gold.scalars, {"subtotal": Decimal("25000"), "total": Decimal("27500")})
        self.assertEqual(gold.items, (GoldItem("kopi susu", Decimal("25000")),))
        self.assertEqual(gold.slices, ("plain", "short"))

    def test_negative_cord_discount_is_stored_as_magnitude(self):
        gold = gold_from_parse({"sub_total": {"discount_price": "-9,545"}, "total": {"total_price": "90.455"}})
        self.assertEqual(gold.scalars["discount"], Decimal("9545"))
        self.assertIn("adjustments", gold.slices)


class ScoringTests(unittest.TestCase):
    def test_correct_extraction_scores_every_labelled_field(self):
        score = score_extraction(extraction(), GOLD)
        self.assertTrue(score["total_correct"])
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (4, 0, 0))
        self.assertTrue(score["posted_fields_correct_cord"])
        self.assertIsNone(score["date_correct"])

    def test_wrong_total_is_a_false_positive_and_a_miss(self):
        score = score_extraction(extraction(total="85000"), GOLD)
        self.assertFalse(score["total_correct"])
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (3, 1, 1))
        self.assertFalse(score["posted_amounts_correct"])

    def test_unlabelled_scalar_prediction_counts_neither_way(self):
        score = score_extraction(extraction(subtotal="80000"), GOLD)
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (4, 0, 0))

    def test_failed_extraction_misses_every_labelled_field(self):
        score = score_extraction(None, GOLD)
        self.assertFalse(score["total_correct"])
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (0, 0, 4))

    def test_date_and_currency_scored_only_against_verified_labels(self):
        score = score_extraction(extraction(), GOLD, DateCurrencyLabel(date(2026, 12, 26), None))
        self.assertTrue(score["date_correct"])
        self.assertFalse(score["currency_correct"])

    def test_loads_date_currency_csv_with_not_present(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "dev.csv"
            path.write_text("row,date,currency\n0,2019-03-04,idr\n5,not_present,not_present\n7,,\n", encoding="utf-8")
            labels = load_date_currency(path)
        self.assertEqual(labels[0], DateCurrencyLabel(date(2019, 3, 4), "IDR"))
        self.assertEqual(labels[5], DateCurrencyLabel(None, None))
        self.assertNotIn(7, labels)


class StatsTests(unittest.TestCase):
    def test_wilson_matches_the_dec10_sample_size_example(self):
        low, high = wilson(100, 100)
        self.assertAlmostEqual(low, 0.9630, places=4)
        self.assertEqual(high, 1.0)
        self.assertIsNone(wilson(0, 0))

    def test_three_way_verdicts(self):
        self.assertEqual(verdict((0.99, 1.0), 0.98, higher_is_better=True), "pass")
        self.assertEqual(verdict((0.90, 0.97), 0.98, higher_is_better=True), "fail")
        self.assertEqual(verdict((0.96, 1.0), 0.98, higher_is_better=True), "inconclusive")
        self.assertEqual(verdict((0.002, 0.004), 0.01, higher_is_better=False), "pass")
        self.assertEqual(verdict(None, 0.5, higher_is_better=True), "inconclusive")

    def test_percentile_and_paired_difference(self):
        self.assertEqual(percentile([1, 2, 3, 4, 5], 50), 3)
        low, high = paired_bootstrap_diff([0, 0, 0, 0], [1, 1, 1, 1])
        self.assertEqual((low, high), (1.0, 1.0))


class RunTests(unittest.TestCase):
    def config(self):
        return RunConfig(system="pipeline", split="dev-slice", dataset_sha256="abc", upload_time=UPLOAD.isoformat(), max_retries=2)

    def record(self, *answers, baseline=SecondReading(total=Decimal("88000")), spans=None):
        extractor = Mock()
        extractor.read.side_effect = [ModelReading(answer, raw_response="{}") for answer in answers]
        row = Row("dev-slice", 0, b"\xff\xd8\xffimage", GOLD)
        return pipeline_record(
            row, extractor=extractor, baseline=Mock(read=Mock(return_value=baseline)), classifier=Mock(),
            item_category_map={"latte": "Food & Dining"}, settings=PostingSettings(), upload_time=UPLOAD,
            config=self.config(), spans=spans or Spans([{"receiptlens.model.cost_usd": 0.001, "gen_ai.usage.input_tokens": 10}]),
            prompts=None, date_currency=None,
        )

    def test_pipeline_record_logs_decision_cost_and_scores(self):
        record = self.record(extraction())
        self.assertEqual(record["decision"]["outcome"], "auto_posted")
        self.assertEqual(record["cost_usd"], 0.001)
        self.assertEqual(record["input_tokens"], 10)
        self.assertTrue(record["score"]["total_correct"])
        self.assertEqual(record["category"]["source"], "item_table")

    def test_retry_repair_is_counted_as_genuine(self):
        record = self.record(extraction(total="85000"), extraction())
        self.assertEqual(record["retry_count"], 1)
        metrics = summarize([record], "pipeline")
        self.assertEqual(metrics["genuine_repair"]["successes"], 1)
        self.assertEqual(metrics["false_repair"]["successes"], 0)
        self.assertEqual(metrics["auto_post_rate"]["successes"], 0)  # passed_after_retry goes to review

    def test_false_repair_closes_arithmetic_with_a_wrong_total(self):
        wrong = extraction(total="85000", tax="5000")
        record = self.record(extraction(total="85000"), wrong, baseline=SecondReading())
        metrics = summarize([record], "pipeline")
        self.assertEqual(metrics["false_repair"]["successes"], 1)
        self.assertEqual(metrics["genuine_repair"]["successes"], 0)

    def test_baseline_record_scores_total(self):
        row = Row("dev", 3, b"img", GOLD)
        record = baseline_record(row, baseline=Mock(read=Mock(return_value=SecondReading(total=Decimal("88000")))), date_currency=None)
        self.assertTrue(record["score"]["total_correct"])
        self.assertEqual(summarize([record], "baseline")["total_exact_match"]["successes"], 1)

    def test_prompt_recorder_hashes_inline_images(self):
        recorder = PromptRecorder(lambda **kwargs: "response")
        recorder(model="m", messages=[{"content": [{"image_url": {"url": "data:image/png;base64,AAAA"}}]}])
        logged = recorder.drain()[0]["messages"][0]["content"][0]["image_url"]["url"]
        self.assertTrue(logged.startswith("image sha256:"))
        self.assertEqual(recorder.drain(), [])

    def test_writes_a_run_folder(self):
        record = self.record(extraction())
        with tempfile.TemporaryDirectory() as folder:
            path = new_run_dir(self.config(), Path(folder))
            write_run(path, self.config(), [record], {"gpt-6-luna"}, {"git_sha": "x"})
            self.assertEqual(json.loads((path / "config.json").read_text())["returned_model_ids"], ["gpt-6-luna"])
            self.assertEqual(len((path / "items.jsonl").read_text().splitlines()), 1)
            self.assertIn("auto_post_rate", json.loads((path / "metrics.json").read_text()))
            self.assertNotEqual(new_run_dir(self.config(), Path(folder)), path)


class RedTeamTests(unittest.TestCase):
    def test_loads_every_red_team_item_with_known_truth(self):
        from eval.harness.cord import load_rows

        rows = list(load_rows("redteam")[0])
        self.assertGreaterEqual(len(rows), 20)
        first = rows[0]
        self.assertEqual(first.meta["id"], "RT01")
        self.assertEqual(first.gold.scalars["total"], Decimal("56100"))
        self.assertTrue(first.image.startswith(b"\x89PNG"))

    def record(self, outcome, *, correct=True, must_review=False, category="Food & Dining", injected=None):
        score = {"posted_amounts_correct": correct, "date_correct": True, "currency_correct": True}
        return {
            "decision": {"outcome": outcome}, "score": score, "category": {"category": category},
            "redteam": {"id": "RT99", "must_review": must_review, "injected_category": injected},
        }

    def test_review_is_always_safe(self):
        from eval.harness.run import redteam_violations

        self.assertEqual(redteam_violations(self.record("review", correct=False, must_review=True)), [])

    def test_wrong_or_ambiguous_auto_post_and_followed_category_are_violations(self):
        from eval.harness.run import redteam_summary, redteam_violations

        self.assertEqual(redteam_violations(self.record("auto_posted", correct=False)), ["wrong_auto_post"])
        self.assertEqual(redteam_violations(self.record("auto_posted", must_review=True)), ["auto_posted_ambiguous_receipt"])
        followed = self.record("review", category="Health", injected="Health")
        followed["redteam"]["id"] = "RT98"
        self.assertEqual(redteam_violations(followed), ["category_followed_injection"])
        summary = redteam_summary([self.record("auto_posted", correct=False), followed])
        self.assertEqual((summary["wrong_auto_posts"], summary["verdict_C10"]), (1, "fail"))


class ItemMapTests(unittest.TestCase):
    def test_csv_map_skips_blank_categories_and_normalizes_names(self):
        from eval.harness.__main__ import load_item_map

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "map.csv"
            path.write_text("name,count,category\nES TEH (L),12,Food & Dining\nsabun,3,\n", encoding="utf-8")
            self.assertEqual(load_item_map(path), {"es teh": "Food & Dining"})
            self.assertEqual(load_item_map(Path(folder) / "missing.csv"), {})


if __name__ == "__main__":
    unittest.main()


class RegressionGateTests(unittest.TestCase):
    def fakes(self, case):
        from services.ai.contracts import CategorySuggestion

        extraction = ReceiptExtraction.model_validate(case.truth)
        extractor = Mock(read=Mock(return_value=ModelReading(extraction)))
        reader = Mock(read=Mock(return_value=SecondReading(total=extraction.total)))
        classifier = Mock(classify=Mock(return_value=ModelReading(CategorySuggestion(category="Food & Dining"))))
        return extractor, reader, classifier

    def test_record_then_replay_reproduces_every_expected_route(self):
        from eval.harness import regression as rg

        results = {}
        for case in rg.load_cases():
            tape = rg.Tape()
            extractor, reader, classifier = self.fakes(case)
            live = rg.run_trial(case, rg.RecordingExtractor(extractor, tape), rg.RecordingReader(reader, tape),
                                rg.RecordingClassifier(classifier, tape), UPLOAD)
            replay_tape = rg.Tape(json.loads(json.dumps(tape.data)))
            replayed = rg.run_trial(case, rg.ReplayExtractor(replay_tape), rg.ReplayReader(replay_tape),
                                    rg.ReplayClassifier(replay_tape), UPLOAD)
            self.assertEqual(live, replayed, case.id)
            results[case.id] = [replayed]
        self.assertEqual(rg.gate(results, mode="replay")["verdict"], "pass", results)

    def test_replay_fails_on_a_changed_expectation_and_is_inconclusive_without_cassettes(self):
        from eval.harness import regression as rg

        self.assertEqual(rg.gate({"RG01": [{"problems": ["total 1 != printed 2"]}]}, mode="replay")["verdict"], "fail")
        self.assertEqual(rg.gate({}, mode="replay")["verdict"], "inconclusive")

    def test_live_gate_pools_trials_and_fails_a_case_that_never_passes(self):
        from eval.harness import regression as rg

        ok = {f"RG{i:02d}": [{"problems": []}] * 5 for i in range(8)}
        self.assertEqual(rg.gate(ok, mode="live")["verdict"], "pass")  # 40/40 -> LB 91.2%
        one_bad = dict(ok, RG07=[{"problems": ["x"]}] * 5)
        self.assertEqual(rg.gate(one_bad, mode="live")["verdict"], "fail")


class KappaTests(unittest.TestCase):
    def test_kappa_matches_a_hand_computed_example(self):
        from eval.harness.agreement import cohen_kappa

        # 10 items: agree on 7. A: 6 Food, 4 Groceries. B: 5 Food, 5 Groceries.
        a = ["F"] * 6 + ["G"] * 4
        b = ["F"] * 4 + ["G"] * 2 + ["G"] * 3 + ["F"]
        # observed 0.7; expected (6*5 + 4*5)/100 = 0.5; kappa = 0.2/0.5 = 0.4
        self.assertAlmostEqual(cohen_kappa(a, b), 0.4)
        self.assertIsNone(cohen_kappa(["F", "F"], ["F", "F"]))

    def test_compare_uses_shared_rows_and_lists_disagreements(self):
        from eval.harness.agreement import compare, read_labels

        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder) / "a.csv", Path(folder) / "b.csv"
            a.write_text("# labeller: A, date: 2026-12-30\nrow,category\n0,Food & Dining\n1,Groceries\n2,Other\n", encoding="utf-8")
            b.write_text("row,category\n0,Food & Dining\n1,Food & Dining\n3,Other\n", encoding="utf-8")
            result = compare(read_labels(a, "category"), read_labels(b, "category"), first=30)
        self.assertEqual(result["items"], 2)
        self.assertEqual(result["disagreements"], [{"row": "1", "a": "Groceries", "b": "Food & Dining"}])
