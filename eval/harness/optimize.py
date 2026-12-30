"""Compile the extraction prompt with DSPy BootstrapFewShot (deliverable #9).

    python -m eval.harness optimize --out artifacts/extraction-bootstrap.json
    python -m eval.harness run --system pipeline --split dev --program artifacts/extraction-bootstrap.json --label compiled

Demos come from `train` only. The teacher is the production extractor, so a demo is an answer the
submitted program really gave, kept only if every labelled amount and item name matches CORD.
Demos are added to the first read only; repair and retry prompts are unchanged.
The artifact refers to demo images by train row and SHA-256, so no receipt image is committed.
"""

import json
import random
from base64 import b64decode, b64encode
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import dspy

from eval.harness.cord import Gold, Row
from eval.harness.scoring import score_extraction
from services.ai.contracts import ReceiptExtraction
from services.ai.extraction import CallKind, ReadingFailure, ReceiptExtractor
from services.ai.signatures_v2 import ReceiptExtractionSignature

SPLIT = "train"


def _image(data: bytes) -> dspy.Image:
    mime = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
    return dspy.Image(f"data:{mime};base64,{b64encode(data).decode('ascii')}")


@dataclass
class _Teacher:
    """The production extractor with a spending cap. Shared, not copied, when DSPy copies the program."""

    extractor: ReceiptExtractor
    drain_cost: Callable[[], float]
    max_cost_usd: float
    cost_usd: float = 0.0
    calls: int = 0

    def __deepcopy__(self, memo: dict[int, Any]) -> "_Teacher":
        return self

    def read(self, image: bytes) -> ReceiptExtraction | None:
        if self.cost_usd >= self.max_cost_usd:
            return None
        self.calls += 1
        result = self.extractor.read(image, CallKind.EXTRACT, None).result
        self.cost_usd += self.drain_cost()
        return None if isinstance(result, ReadingFailure) else result


class _ProductionRead(dspy.Predict):
    """A DSPy predictor whose model call is the production adapter, so the optimizer sees the real program."""

    def __init__(self, teacher: _Teacher) -> None:
        super().__init__(ReceiptExtractionSignature)
        self.teacher_port = teacher

    def forward(self, **kwargs: Any) -> dspy.Prediction:
        image: dspy.Image = kwargs["receipt_image"]
        prediction = dspy.Prediction(extraction=self.teacher_port.read(b64decode(image.url.split(",", 1)[1])))
        if dspy.settings.trace is not None:
            dspy.settings.trace.append((self, kwargs, prediction))
        return prediction


def accepts(gold: Gold, extraction: ReceiptExtraction | None) -> bool:
    return "total" in gold.scalars and bool(score_extraction(extraction, gold)["posted_fields_correct_cord"])


def optimize(
    rows: Iterable[Row],
    extractor: ReceiptExtractor,
    drain_cost: Callable[[], float],
    *,
    max_demos: int = 2,
    candidates: int = 40,
    seed: int = 0,
    max_cost_usd: float = 0.5,
) -> dict[str, Any]:
    if max_demos < 1 or candidates < 1 or max_cost_usd <= 0:
        raise ValueError("max_demos, candidates and max_cost_usd must be positive")
    pool = []
    for row in rows:
        if row.split != SPLIT:
            raise ValueError("Demos may come from train only")
        if "total" in row.gold.scalars and row.gold.items:
            pool.append(row)
    sample = random.Random(seed).sample(pool, min(candidates, len(pool)))
    if not sample:
        raise ValueError("No labelled train receipts to optimize on")
    trainset = [
        dspy.Example(receipt_image=_image(row.image), gold=row.gold).with_inputs("receipt_image") for row in sample
    ]
    by_url = {example.receipt_image.url: row for example, row in zip(trainset, sample)}
    teacher = _Teacher(extractor, drain_cost, max_cost_usd)
    compiled = dspy.BootstrapFewShot(
        metric=lambda example, prediction, trace=None: accepts(example.gold, prediction.extraction),
        max_bootstrapped_demos=max_demos, max_labeled_demos=0, max_rounds=1,
    ).compile(_ProductionRead(teacher), trainset=trainset)
    demos = []
    for demo in compiled.demos:
        row = by_url[demo["receipt_image"].url]
        demos.append({
            "row": row.index, "image_sha256": row.image_sha256,
            "extraction": demo["extraction"].model_dump(mode="json"),
        })
    return {
        "optimizer": "dspy.BootstrapFewShot", "dspy_version": dspy.__version__,
        "signature": ReceiptExtractionSignature.__name__, "instructions": ReceiptExtractionSignature.instructions,
        "metric": "every labelled amount and item name matches CORD",
        "split": SPLIT, "seed": seed, "candidates": len(sample), "max_demos": max_demos,
        "teacher_calls": teacher.calls, "optimization_cost_usd": teacher.cost_usd, "max_cost_usd": max_cost_usd,
        "demos": demos,
    }


def load_demos(path: Path, rows: Iterable[Row]) -> list[dict[str, Any]]:
    """Rebuild the demos of an artifact from the local train rows. Fails if the prompt or an image changed."""
    program = json.loads(path.read_text(encoding="utf-8"))
    if program["split"] != SPLIT:
        raise ValueError("Demos may come from train only")
    if program["instructions"] != ReceiptExtractionSignature.instructions:
        raise ValueError("The extraction instructions changed since this program was compiled. Compile it again.")
    wanted = {demo["row"]: demo for demo in program["demos"]}
    images = {row.index: row for row in rows if row.index in wanted}
    demos = []
    for index, demo in wanted.items():
        if index not in images or images[index].image_sha256 != demo["image_sha256"]:
            raise ValueError(f"Train row {index} does not match the compiled program")
        demos.append({
            "receipt_image": _image(images[index].image),
            "extraction": ReceiptExtraction.model_validate(demo["extraction"]),
        })
    return demos
