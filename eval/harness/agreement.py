"""Cohen's kappa between two labellers' CSV files (#24, #25).

    python -m eval.harness kappa eval/judge/labels/gal.csv eval/judge/labels/ido.csv --column category --first 30

Each file has a `row` column plus one column per labelled dimension (e.g. `category`, `decision`).
Only rows labelled by both are compared. The script computes agreement; the labels stay human.
"""

import csv
from collections import Counter
from pathlib import Path
from typing import Any


def read_labels(path: Path, column: str) -> dict[str, str]:
    with path.open(newline="", encoding="utf-8") as source:
        lines = [line for line in source if not line.startswith("#")]  # allow '# labeller: ..., date: ...' headers
    labels = {}
    for record in csv.DictReader(lines):
        value = (record.get(column) or "").strip()
        if value:
            labels[record["row"].strip()] = value
    return labels


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    """Cohen's kappa for two raters over the same items; None if undefined (expected agreement is 1)."""
    if len(a) != len(b) or not a:
        raise ValueError("need two non-empty label lists of the same length")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    count_a, count_b = Counter(a), Counter(b)
    expected = sum(count_a[label] * count_b[label] for label in count_a.keys() | count_b.keys()) / (n * n)
    return None if expected == 1 else (observed - expected) / (1 - expected)


def _row_key(row: str) -> tuple[int, str]:
    return (int(row), row) if row.isdigit() else (10**9, row)


def compare(a: dict[str, str], b: dict[str, str], first: int | None = None) -> dict[str, Any]:
    rows = sorted(a.keys() & b.keys(), key=_row_key)[:first]
    left, right = [a[row] for row in rows], [b[row] for row in rows]
    labels = sorted(set(left) | set(right))
    return {
        "items": len(rows),
        "observed_agreement": sum(x == y for x, y in zip(left, right)) / len(rows) if rows else None,
        "kappa": cohen_kappa(left, right) if rows else None,
        "confusion": {x: {y: sum(1 for p, q in zip(left, right) if p == x and q == y) for y in labels} for x in labels},
        "disagreements": [{"row": row, "a": a[row], "b": b[row]} for row in rows if a[row] != b[row]],
    }
