"""The deterministic auto-post decision, independent of category and model SDKs."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from iso4217 import Currency

from services.ai.contracts import Decision, DecisionOutcome, GateResults, GateStatus, ReceiptExtraction, ReviewReason
from services.ai.extraction import ReceiptReadings, SecondReading

_CURRENCY_CODES = frozenset(currency.code for currency in Currency)


@dataclass(frozen=True)
class PostingSettings:
    base_currency: str = "IDR"
    amount_threshold: Decimal = Decimal("500000")
    evaluation_zone: ZoneInfo = field(default_factory=lambda: ZoneInfo("Asia/Jakarta"))
    retry_promotion_enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.retry_promotion_enabled, bool):
            raise ValueError("Retry promotion must be a Boolean")
        if not isinstance(self.evaluation_zone, ZoneInfo):
            raise ValueError("Evaluation zone must be an IANA time zone")
        if self.base_currency not in _CURRENCY_CODES:
            raise ValueError("Base currency must be an ISO 4217 code")
        if (
            not isinstance(self.amount_threshold, Decimal)
            or not self.amount_threshold.is_finite()
            or self.amount_threshold < 0
        ):
            raise ValueError("Amount threshold must be finite and non-negative")


def _status(passes: bool) -> GateStatus:
    return GateStatus.PASS if passes else GateStatus.FAIL


def _complete(receipt: ReceiptExtraction) -> bool:
    return (
        receipt.date is not None
        and receipt.currency in _CURRENCY_CODES
        and receipt.total is not None
        and receipt.total >= 0
        and bool(receipt.line_items)
        and all(item.name is not None and item.name.strip() and item.line_total is not None for item in receipt.line_items)
    )


def _amount(receipt: ReceiptExtraction, settings: PostingSettings) -> GateStatus:
    if receipt.currency is not None and receipt.currency != settings.base_currency:
        return GateStatus.FAIL
    if receipt.total is not None and receipt.total > settings.amount_threshold:
        return GateStatus.FAIL
    return GateStatus.NOT_APPLICABLE if receipt.total is None or receipt.currency is None else GateStatus.PASS


def _second_reader(receipt: ReceiptExtraction, baseline: SecondReading) -> GateStatus:
    comparisons = []
    if baseline.total is not None:
        comparisons.append(baseline.total == receipt.total)
    if baseline.date is not None:
        comparisons.append(baseline.date == receipt.date)
    return _status(all(comparisons)) if comparisons else GateStatus.NOT_APPLICABLE


def evaluate(readings: ReceiptReadings, settings: PostingSettings, *, upload_time: datetime) -> Decision:
    if upload_time.utcoffset() is None:
        raise ValueError("Upload time must be timezone-aware")

    extraction = readings.extraction
    receipt = extraction.final
    if receipt is None:
        failure = extraction.failure
        return Decision(
            outcome=DecisionOutcome.REVIEW,
            gate_results=GateResults(
                arithmetic=GateStatus.NOT_APPLICABLE, completeness=GateStatus.NOT_APPLICABLE,
                date=GateStatus.NOT_APPLICABLE, amount=GateStatus.NOT_APPLICABLE, second_reader=GateStatus.NOT_APPLICABLE,
            ),
            retry_count=extraction.retry_count,
            reasons=(failure.reason if failure else ReviewReason.EXTRACTION_FAILED,),
            error_message=failure.message if failure else "No valid extraction",
        )

    assert extraction.arithmetic is not None
    upload_date = upload_time.astimezone(settings.evaluation_zone).date()
    gates = GateResults(
        arithmetic=extraction.arithmetic.status,
        completeness=_status(_complete(receipt)),
        date=GateStatus.NOT_APPLICABLE if receipt.date is None else _status((receipt.date - upload_date).days <= 1),
        amount=_amount(receipt, settings),
        second_reader=_second_reader(receipt, readings.second_reader),
    )
    reasons = gates.failed_reasons
    if extraction.retry_count and gates.arithmetic is GateStatus.PASS and not settings.retry_promotion_enabled:
        reasons = (*reasons, ReviewReason.PASSED_AFTER_RETRY)
    return Decision(
        outcome=DecisionOutcome.REVIEW if reasons else DecisionOutcome.AUTO_POSTED,
        gate_results=gates, retry_count=extraction.retry_count, reasons=reasons,
    )
