"""Per-receipt scores against CORD labels and the human-verified date/currency sample.

Scoring rules (to be frozen with the `m2-contract` tag):
- A gold field missing from CORD is unscorable: predictions for it count neither way.
- Amounts compare as exact Decimals after `cord.parse_amount` normalization.
- Field F1 is micro-averaged over: labelled scalar amounts, the multiset of item names
  (case-folded, whitespace-collapsed) and the multiset of item line totals.
- A failed extraction scores every labelled field as missed.
"""

import csv
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from eval.harness.cord import SCALAR_FIELDS, Gold, normalize_name
from services.ai.contracts import ReceiptExtraction

NOT_PRESENT = "not_present"


@dataclass(frozen=True)
class DateCurrencyLabel:
    date: date | None  # None means verified as not printed
    currency: str | None


def load_date_currency(path: Path) -> dict[int, DateCurrencyLabel]:
    """CSV with columns row,date,currency; each value is printed text or `not_present`."""
    if not path.exists():
        return {}
    labels = {}
    with path.open(newline="", encoding="utf-8") as source:
        for line in csv.DictReader(source):
            raw_date, raw_currency = line["date"].strip(), line["currency"].strip()
            if not raw_date or not raw_currency:
                continue  # not labelled yet: unscorable
            labels[int(line["row"])] = DateCurrencyLabel(
                None if raw_date == NOT_PRESENT else date.fromisoformat(raw_date),
                None if raw_currency == NOT_PRESENT else raw_currency.upper(),
            )
    return labels


def _multiset_counts(predicted: Counter, expected: Counter) -> tuple[int, int, int]:
    tp = sum((predicted & expected).values())
    return tp, predicted.total() - tp, expected.total() - tp


def score_extraction(
    extraction: ReceiptExtraction | None, gold: Gold, date_currency: DateCurrencyLabel | None = None,
) -> dict:
    scalars_correct = {}
    tp = fp = fn = 0
    for name in SCALAR_FIELDS:
        if name not in gold.scalars:
            continue
        predicted = getattr(extraction, name) if extraction is not None else None
        correct = predicted is not None and predicted == gold.scalars[name]
        scalars_correct[name] = correct
        tp += correct
        fn += not correct
        fp += predicted is not None and not correct

    items = extraction.line_items if extraction is not None else ()
    names = _multiset_counts(
        Counter(normalize_name(item.name) for item in items if item.name),
        Counter(item.name for item in gold.items),
    )
    amounts = _multiset_counts(
        Counter(item.line_total for item in items if item.line_total is not None),
        Counter(item.line_total for item in gold.items if item.line_total is not None),
    )
    for part in (names, amounts):
        tp, fp, fn = tp + part[0], fp + part[1], fn + part[2]

    amounts_correct = all(scalars_correct.values()) and amounts[1] == amounts[2] == 0
    result = {
        "total_correct": scalars_correct.get("total"),
        "scalars_correct": scalars_correct,
        "tp": tp, "fp": fp, "fn": fn,
        "posted_amounts_correct": extraction is not None and amounts_correct,
        "posted_fields_correct_cord": extraction is not None and amounts_correct and names[1] == names[2] == 0,
        "date_correct": None,
        "currency_correct": None,
    }
    if date_currency is not None:
        result["date_correct"] = extraction is not None and extraction.date == date_currency.date
        result["currency_correct"] = extraction is not None and extraction.currency == date_currency.currency
    return result
