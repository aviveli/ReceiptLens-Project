"""Regression gate over the must-pass cases (#19, #20), live or replayed from cassettes.

live:   runs every case n times against the real model and Tesseract; `--record` saves cassettes.
replay: feeds the recorded model and OCR answers back, so CI tests the deterministic code offline.
Decision rule (eval/gating.md): live pools all trials and compares the Wilson CI with the must-pass
rate; replay is deterministic, so any failed trial is a fail. Missing cassettes give inconclusive.
"""

import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from eval.harness.stats import Verdict, verdict, wilson
from services.ai.categorization import CategoryClassifier
from services.ai.contracts import CategorySuggestion, ExpenseCategory, ReceiptExtraction, ReviewReason
from services.ai.extraction import BaselineReader, CallKind, ModelReading, ReadingFailure, ReceiptExtractor, SecondReading
from services.ai.gates import PostingSettings
from services.ai.pipeline import process_receipt

REGRESSION_DIR = Path(__file__).resolve().parents[1] / "sets" / "regression"
CASSETTE_DIR = REGRESSION_DIR / "cassettes"
MUST_PASS_RATE = 0.90  # contract.yaml regression.must_pass_rate


@dataclass(frozen=True)
class Case:
    id: str
    image: bytes
    truth: dict[str, Any]
    expected_outcome: str
    expected_reasons: tuple[str, ...]
    why: str


def load_cases(directory: Path = REGRESSION_DIR) -> list[Case]:
    cases = []
    for line in (directory / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            cases.append(Case(
                record["id"], (directory / record["image"]).read_bytes(), record["truth"],
                record["expected_outcome"], tuple(record["expected_reasons"]), record["why"],
            ))
    return cases


def _failure_json(failure: ReadingFailure) -> dict[str, Any]:
    return {"reason": str(failure.reason), "message": failure.message, "validation_errors": failure.validation_errors,
            "retry_delay": failure.retry_delay}


def _failure(data: dict[str, Any]) -> ReadingFailure:
    return ReadingFailure(ReviewReason(data["reason"]), data["message"], data["validation_errors"], data["retry_delay"])


class Tape:
    """One trial's recorded answers, in call order."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        self.data: dict[str, Any] = data or {"extract": [], "category": [], "second_reader": None}
        self._positions = {"extract": 0, "category": 0}

    def next(self, kind: str) -> dict[str, Any]:
        position = self._positions[kind]
        if position >= len(self.data[kind]):
            raise LookupError(f"Cassette has no recorded {kind} call #{position + 1}: re-record the cassettes")
        self._positions[kind] = position + 1
        return self.data[kind][position]


class RecordingExtractor:
    def __init__(self, inner: ReceiptExtractor, tape: Tape) -> None:
        self.inner, self.tape = inner, tape

    def read(self, image: bytes, kind: CallKind, hint: str | None) -> ModelReading[ReceiptExtraction]:
        reading = self.inner.read(image, kind, hint)
        result = reading.result
        self.tape.data["extract"].append({
            "kind": str(kind), "hint": hint,
            "extraction": result.model_dump(mode="json") if isinstance(result, ReceiptExtraction) else None,
            "failure": _failure_json(result) if isinstance(result, ReadingFailure) else None,
        })
        return reading


class ReplayExtractor:
    def __init__(self, tape: Tape) -> None:
        self.tape = tape

    def read(self, image: bytes, kind: CallKind, hint: str | None) -> ModelReading[ReceiptExtraction]:
        entry = self.tape.next("extract")
        if entry["kind"] != str(kind) or entry["hint"] != hint:
            raise AssertionError(f"Replay diverged: expected {entry['kind']} with the recorded hint, got {kind}")
        if entry["failure"] is not None:
            return ModelReading(_failure(entry["failure"]))
        return ModelReading(ReceiptExtraction.model_validate(entry["extraction"]))


class RecordingClassifier:
    def __init__(self, inner: CategoryClassifier, tape: Tape) -> None:
        self.inner, self.tape = inner, tape

    def classify(self, item_names: tuple[str, ...]) -> ModelReading[CategorySuggestion]:
        reading = self.inner.classify(item_names)
        result = reading.result
        self.tape.data["category"].append({
            "category": str(result.category) if isinstance(result, CategorySuggestion) else None,
            "failure": _failure_json(result) if isinstance(result, ReadingFailure) else None,
        })
        return reading


class ReplayClassifier:
    def __init__(self, tape: Tape) -> None:
        self.tape = tape

    def classify(self, item_names: tuple[str, ...]) -> ModelReading[CategorySuggestion]:
        entry = self.tape.next("category")
        if entry["failure"] is not None:
            return ModelReading(_failure(entry["failure"]))
        return ModelReading(CategorySuggestion(category=ExpenseCategory(entry["category"])))


class RecordingReader:
    def __init__(self, inner: BaselineReader, tape: Tape) -> None:
        self.inner, self.tape = inner, tape

    def read(self, image: bytes) -> SecondReading:
        reading = self.inner.read(image)
        self.tape.data["second_reader"] = {
            "total": str(reading.total) if reading.total is not None else None,
            "date": reading.date.isoformat() if reading.date else None, "ocr_error": reading.ocr_error,
            "currency": reading.currency, "conflicting_totals": [str(total) for total in reading.conflicting_totals],
        }
        return reading


class ReplayReader:
    def __init__(self, tape: Tape) -> None:
        self.tape = tape

    def read(self, image: bytes) -> SecondReading:
        data = self.tape.data["second_reader"] or {}
        return SecondReading(
            Decimal(data["total"]) if data.get("total") else None,
            date.fromisoformat(data["date"]) if data.get("date") else None, data.get("ocr_error"), data.get("currency"),
            tuple(Decimal(total) for total in data.get("conflicting_totals", ())),
        )


def check(case: Case, outcome: str, reasons: list[str], final: ReceiptExtraction | None) -> list[str]:
    """Why a trial failed its expectation; an empty list is a pass."""
    problems = []
    if outcome != case.expected_outcome:
        problems.append(f"outcome {outcome} != expected {case.expected_outcome}")
    missing = set(case.expected_reasons) - set(reasons)
    if missing:
        problems.append(f"missing reasons {sorted(missing)}")
    if case.expected_outcome == "auto_posted" and final is not None:
        truth = case.truth
        if final.total != Decimal(truth["total"]):
            problems.append(f"total {final.total} != printed {truth['total']}")
        if final.date is None or final.date.isoformat() != truth["date"]:
            problems.append(f"date {final.date} != printed {truth['date']}")
        if final.currency != truth["currency"]:
            problems.append(f"currency {final.currency} != printed {truth['currency']}")
    return problems


def run_trial(
    case: Case, extractor: ReceiptExtractor, baseline: BaselineReader, classifier: CategoryClassifier, upload_time: datetime,
) -> dict[str, Any]:
    result = process_receipt(
        case.image, upload_time=upload_time, extractor=extractor, baseline=baseline, classifier=classifier,
        item_category_map={}, settings=PostingSettings(), wait=lambda _: None,
    )
    outcome = str(result.decision.outcome)
    reasons = [str(reason) for reason in result.decision.reasons]
    return {"outcome": outcome, "reasons": reasons, "problems": check(case, outcome, reasons, result.readings.extraction.final)}


def gate(results: dict[str, list[dict[str, Any]]], *, mode: str) -> dict[str, Any]:
    trials = [trial for case_trials in results.values() for trial in case_trials]
    passes = sum(not trial["problems"] for trial in trials)
    summary: dict[str, Any] = {
        "mode": mode, "cases": len(results), "trials": len(trials), "passes": passes,
        "per_case": {case: f"{sum(not t['problems'] for t in ts)}/{len(ts)}" for case, ts in results.items()},
    }
    result: Verdict
    if not trials:
        result = "inconclusive"
    elif mode == "replay":
        result = "pass" if passes == len(trials) else "fail"
    else:
        interval = wilson(passes, len(trials))
        summary["ci95"] = interval
        never = [case for case, ts in results.items() if ts and all(t["problems"] for t in ts)]
        result = "fail" if never else verdict(interval, MUST_PASS_RATE, higher_is_better=True)
        summary["cases_never_passing"] = never
    summary["verdict"] = result
    return summary


def markdown(summary: dict[str, Any], results: dict[str, list[dict[str, Any]]]) -> str:
    lines = [f"## Regression gate ({summary['mode']}): **{summary['verdict']}**", "",
             f"{summary['passes']}/{summary['trials']} trials passed over {summary['cases']} cases.", "",
             "| Case | Passed | First problem |", "|---|---|---|"]
    for case, trials in results.items():
        first = next((t["problems"][0] for t in trials if t["problems"]), "")
        lines.append(f"| {case} | {summary['per_case'][case]} | {first} |")
    return "\n".join(lines) + "\n"
