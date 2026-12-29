"""Map-first categorization and a port for the optional text-model call."""

import logging
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from time import sleep
from typing import Protocol

from services.ai.contracts import CategoryAssignment, CategorySource, CategorySuggestion, ExpenseCategory, ReceiptExtraction
from services.ai.extraction import ModelReading, call_with_attempts

_SIZE_MARKER = re.compile(r"\(\s*(?:xxs|xs|s|m|l|xl|xxl|small|medium|large|regular)\s*\)")
_QUANTITY_MARKER = re.compile(r"(?<!\w)(?:[0-9]+\s*[x\u00d7]|[x\u00d7]\s*[0-9]+)(?!\w)")
_ATTACHED_QUANTITY = re.compile(r"^\s*[0-9]+\s*[x\u00d7](?=[^\W\d_])|\u00d7\s*[0-9]+\s*$")
_LOGGER = logging.getLogger(__name__)


class CategoryClassifier(Protocol):
    def classify(self, item_names: tuple[str, ...]) -> ModelReading[CategorySuggestion]: ...


@dataclass(frozen=True)
class CategorizationResult:
    assignment: CategoryAssignment
    attempts: tuple[ModelReading[CategorySuggestion], ...] = ()


def normalize_item_name(name: str) -> str:
    name = _SIZE_MARKER.sub(" ", name.casefold())
    name = _ATTACHED_QUANTITY.sub(" ", name)
    name = _QUANTITY_MARKER.sub(" ", name)
    return " ".join(re.sub(r"[\W_]+", " ", name).split())


# Bags and Fees describe extra lines, not what the receipt was for (category list v2, M2).
# They decide a receipt only when every named item maps to one of them.
SECONDARY_CATEGORIES = frozenset({ExpenseCategory.BAGS, ExpenseCategory.FEES})


def _largest(spend: dict[ExpenseCategory, Fraction]) -> ExpenseCategory:
    return max((category for category in ExpenseCategory if category in spend), key=spend.__getitem__)


def categorize(
    receipt: ReceiptExtraction | None,
    item_category_map: Mapping[str, ExpenseCategory],
    classifier: CategoryClassifier,
    *,
    max_call_attempts: int = 2,
    wait: Callable[[float], None] = sleep,
) -> CategorizationResult:
    """Use normalized map keys and send only original, nonblank names on a miss.

    Bags and Fees never outweigh other items: the largest-spend rule runs over the other matched
    categories, and the model sees only the names not mapped to Bags or Fees.
    """
    unmapped: list[str] = []
    primary: dict[ExpenseCategory, Fraction] = {}
    secondary: dict[ExpenseCategory, Fraction] = {}
    invalid_mapping = False
    for item in receipt.line_items if receipt is not None else ():
        if item.name is None or not item.name.strip():
            continue
        normalized = normalize_item_name(item.name)
        mapped = item_category_map.get(normalized) if normalized else None
        if mapped is None:
            unmapped.append(item.name)
            continue
        try:
            category = ExpenseCategory(mapped)
        except ValueError:
            invalid_mapping = True
            continue
        spend = secondary if category in SECONDARY_CATEGORIES else primary
        spend.setdefault(category, Fraction())
        if item.line_total is not None:
            spend[category] += Fraction(item.line_total)

    if invalid_mapping:
        _LOGGER.warning("Item Category Map contains an invalid category for a matched item")
    if primary:
        return CategorizationResult(CategoryAssignment(category=_largest(primary), source=CategorySource.ITEM_TABLE))
    if secondary and not unmapped and not invalid_mapping:
        return CategorizationResult(CategoryAssignment(category=_largest(secondary), source=CategorySource.ITEM_TABLE))

    attempts = ()
    if unmapped and not invalid_mapping:
        attempts = call_with_attempts(
            lambda: classifier.classify(tuple(unmapped)), max_call_attempts=max_call_attempts, wait=wait,
        )
        suggestion = attempts[-1].result
        if isinstance(suggestion, CategorySuggestion):
            return CategorizationResult(CategoryAssignment(category=suggestion.category, source=CategorySource.LLM), attempts)
    return CategorizationResult(CategoryAssignment(category="UNCATEGORIZED", source=CategorySource.NONE), attempts)
