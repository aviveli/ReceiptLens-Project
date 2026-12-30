import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from litellm import ModelResponse

from eval.harness.__main__ import spans_cost
from eval.harness.cord import Gold, GoldItem, Row
from eval.harness.optimize import load_demos, optimize
from services.ai.contracts import ReceiptExtraction, ReviewReason
from services.ai.extraction import CallKind, ModelReading, ReadingFailure
from services.ai.vlm import LiteLLMReceiptExtractor


def row(index, split="train"):
    amount = Decimal(1000 + index)
    return Row(split, index, b"\xff\xd8\xff" + bytes([index]), Gold({"total": amount}, (GoldItem("latte", amount),)))


def answer(index, total=None):
    amount = str(1000 + index)
    return ReceiptExtraction.model_validate({"line_items": [{"name": "Latte", "line_total": amount}], "total": total or amount})


class FakeExtractor:
    """Reads the row index from the last image byte. Rows in `wrong` get a wrong total; rows in `failed` fail."""

    def __init__(self, wrong=(), failed=()):
        self.wrong, self.failed, self.seen = wrong, failed, []

    def read(self, image, kind, hint):
        index = image[-1]
        self.seen.append((index, kind, hint))
        if index in self.failed:
            return ModelReading(ReadingFailure(ReviewReason.EXTRACTION_FAILED, "down"))
        return ModelReading(answer(index, "1" if index in self.wrong else None))


class OptimizeTests(unittest.TestCase):
    def test_keeps_only_correct_production_answers(self):
        extractor = FakeExtractor(wrong=range(0, 4), failed=(4, 5))
        program = optimize([row(i) for i in range(8)], extractor, lambda: 0.01, max_demos=2, candidates=8)
        self.assertEqual({demo["row"] for demo in program["demos"]}, {6, 7})
        self.assertEqual({(kind, hint) for _, kind, hint in extractor.seen}, {(CallKind.EXTRACT, None)})
        self.assertAlmostEqual(program["optimization_cost_usd"], 0.01 * program["teacher_calls"])
        self.assertNotIn("base64", json.dumps(program))

    def test_stops_spending_at_the_cap(self):
        program = optimize([row(i) for i in range(8)], FakeExtractor(wrong=range(8)), lambda: 0.2, candidates=8, max_cost_usd=0.5)
        self.assertEqual((program["teacher_calls"], program["demos"]), (3, []))

    def test_cost_counts_failed_answers_and_stops_when_unknown(self):
        cost, tokens = "receiptlens.model.cost_usd", "gen_ai.usage.output_tokens"
        self.assertEqual(spans_cost([{cost: 0.1, tokens: 5}, {cost: 0.2, tokens: 5, "error.type": "validation_failed"}, {"error.type": "Timeout"}]), 0.1 + 0.2)
        with self.assertRaises(SystemExit):
            spans_cost([{tokens: 5}])

    def test_rejects_rows_outside_train(self):
        with self.assertRaisesRegex(ValueError, "train only"):
            optimize([row(1, "dev")], FakeExtractor(), lambda: 0.0)


class CompiledProgramTests(unittest.TestCase):
    def setUp(self):
        self.rows = [row(i) for i in range(4)]
        self.program = optimize(self.rows, FakeExtractor(), lambda: 0.0, max_demos=2)

    def load(self, program, rows):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.json"
            path.write_text(json.dumps(program), encoding="utf-8")
            return load_demos(path, rows)

    def test_rejects_a_changed_image_or_prompt(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.load(self.program, [])
        with self.assertRaisesRegex(ValueError, "Compile it again"):
            self.load({**self.program, "instructions": "old"}, self.rows)

    def test_demos_reach_the_first_read_only(self):
        calls = []

        def complete(**kwargs):
            calls.append(kwargs["messages"])
            content = json.dumps({"extraction": answer(9).model_dump(mode="json")})
            return ModelResponse(model="stub", choices=[{"message": {"content": content}, "finish_reason": "stop"}])

        image = self.rows[0].image
        LiteLLMReceiptExtractor(complete=complete).read(image, CallKind.EXTRACT, None)
        compiled = LiteLLMReceiptExtractor(demos=self.load(self.program, self.rows), complete=complete)
        reading = compiled.read(image, CallKind.EXTRACT, None)
        compiled.read(image, CallKind.RETRY, "total mismatch")
        self.assertEqual(reading.result, answer(9))
        plain, with_demos, retry = calls
        self.assertEqual([len(plain), len(with_demos), len(retry)], [2, 6, 2])
        self.assertEqual((with_demos[0], with_demos[-1]), (plain[0], plain[-1]))
        demo_answer = json.loads(with_demos[2]["content"])
        self.assertEqual(demo_answer["extraction"]["total"], self.program["demos"][0]["extraction"]["total"])


if __name__ == "__main__":
    unittest.main()
