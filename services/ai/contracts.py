"""Provider-independent contracts for the ReceiptLens AI component."""

import re
from datetime import date as CalendarDate
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
    model_validator,
)

_DECIMAL_PATTERN = r"^[+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$"
_MODEL_DECIMAL_PATTERN = r"^[+-]?[0-9]+(?:\.[0-9]+)?$"
_DecimalText = Annotated[str, StringConstraints(pattern=_DECIMAL_PATTERN)]


def _exact_decimal_input(value: object, info: ValidationInfo) -> Decimal | int | str:
    if info.context and info.context.get("model_output"):
        if isinstance(value, str) and re.fullmatch(_MODEL_DECIMAL_PATTERN, value):
            return value
        raise ValueError("Expected a normalized decimal string")
    if isinstance(value, Decimal) or type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(_DECIMAL_PATTERN, value):
        return value
    raise ValueError("Expected a Decimal, integer, or normalized decimal string")


ExactDecimal = Annotated[
    Decimal,
    Field(allow_inf_nan=False),
    BeforeValidator(_exact_decimal_input, json_schema_input_type=_DecimalText | int),
]
_CurrencyCode = Annotated[str, StringConstraints(strict=True, pattern=r"^[A-Z]{3}$")]


class _Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LineItem(_Contract):
    name: str | None = None
    quantity: ExactDecimal | None = None
    unit_price: ExactDecimal | None = None
    line_total: ExactDecimal | None = None


class ReceiptExtraction(_Contract):
    """Normalized receipt fields, not upload metadata or a posting decision."""

    line_items: tuple[LineItem, ...]
    date: CalendarDate | None = None
    currency: _CurrencyCode | None = None
    subtotal: ExactDecimal | None = None
    tax: ExactDecimal | None = None
    service_charge: ExactDecimal | None = None
    discount: ExactDecimal | None = None
    total: ExactDecimal | None = None

    @field_validator("discount")
    @classmethod
    def _discount_magnitude(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and value < 0:
            raise ValueError("Expected a non-negative discount")
        return value

    @field_validator("date", mode="before")
    @classmethod
    def _printed_date(cls, value: object) -> CalendarDate | None:
        if value is None or type(value) is CalendarDate:
            return value
        if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return CalendarDate.fromisoformat(value)
        raise ValueError("Expected a calendar date in YYYY-MM-DD format")


class ExpenseCategory(StrEnum):
    """Version 2 in tie-break order. v2 (M2) appends Bags and Fees after Other, so v1 tie-breaks are unchanged."""

    FOOD_AND_DINING = "Food & Dining"
    GROCERIES = "Groceries"
    TRANSPORT = "Transport"
    SHOPPING = "Shopping"
    HEALTH = "Health"
    ENTERTAINMENT = "Entertainment"
    BILLS_AND_UTILITIES = "Bills & Utilities"
    OTHER = "Other"
    BAGS = "Bags"
    FEES = "Fees"


class CategorySuggestion(_Contract):
    category: ExpenseCategory


class CategorySource(StrEnum):
    ITEM_TABLE = "item_table"
    LLM = "llm"
    NONE = "none"


class CategoryAssignment(_Contract):
    """Initial category assignment, before any human confirmation."""

    category: ExpenseCategory | Literal["UNCATEGORIZED"]
    source: CategorySource

    @model_validator(mode="after")
    def _check_source(self) -> Self:
        if (self.category == "UNCATEGORIZED") != (self.source is CategorySource.NONE):
            raise ValueError("UNCATEGORIZED requires source 'none' and vice versa")
        return self

    @property
    def needs_confirmation(self) -> bool:
        return self.source is not CategorySource.ITEM_TABLE


class GateStatus(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    NOT_APPLICABLE = "not_applicable"


class DecisionOutcome(StrEnum):
    AUTO_POSTED = "auto_posted"
    REVIEW = "review"


class ReviewReason(StrEnum):
    ARITHMETIC_FAILED = "arithmetic_failed"
    INCOMPLETE = "incomplete"
    FUTURE_DATE = "future_date"
    AMOUNT_OVER_THRESHOLD = "amount_over_threshold"
    SECOND_READER_MISMATCH = "second_reader_mismatch"
    PASSED_AFTER_RETRY = "passed_after_retry"
    VALIDATION_FAILED = "validation_failed"
    EXTRACTION_FAILED = "extraction_failed"


_GATE_REASONS = {
    "arithmetic": ReviewReason.ARITHMETIC_FAILED,
    "completeness": ReviewReason.INCOMPLETE,
    "date": ReviewReason.FUTURE_DATE,
    "amount": ReviewReason.AMOUNT_OVER_THRESHOLD,
    "second_reader": ReviewReason.SECOND_READER_MISMATCH,
}


class GateResults(_Contract):
    arithmetic: GateStatus
    completeness: GateStatus
    date: GateStatus
    amount: GateStatus
    second_reader: GateStatus

    @property
    def failed_reasons(self) -> tuple[ReviewReason, ...]:
        return tuple(reason for gate, reason in _GATE_REASONS.items() if getattr(self, gate) is GateStatus.FAIL)


class Decision(_Contract):
    outcome: DecisionOutcome
    gate_results: GateResults
    retry_count: Annotated[int, Field(strict=True, ge=0)]
    reasons: tuple[ReviewReason, ...] = ()
    error_message: str | None = None

    @model_validator(mode="after")
    def _check_outcome(self) -> Self:
        gates = self.gate_results
        required_checks = (gates.arithmetic, gates.completeness, gates.date, gates.amount)
        reasons = set(self.reasons)
        if reasons.intersection(_GATE_REASONS.values()) != set(gates.failed_reasons) or len(reasons) != len(self.reasons):
            raise ValueError("Reasons must list each failed gate exactly once")
        if self.outcome is DecisionOutcome.AUTO_POSTED:
            if self.reasons or any(status is not GateStatus.PASS for status in required_checks):
                raise ValueError("Auto-post requires all mandatory gates to pass and no review reasons")
        elif not self.reasons:
            raise ValueError("A review decision requires at least one reason")
        return self
