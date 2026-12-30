"""The deterministic auto-post decision, independent of category and model SDKs."""

from collections.abc import Mapping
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
    amount_threshold_usd: Decimal = Decimal("200")
    currency_units_per_usd: Mapping[str, Decimal] = field(default_factory=lambda: {"IDR": Decimal("18473")})
    evaluation_zone: ZoneInfo = field(default_factory=lambda: ZoneInfo("Asia/Jakarta"))
    retry_promotion_enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.retry_promotion_enabled, bool):
            raise ValueError("Retry promotion must be a Boolean")
        if not isinstance(self.evaluation_zone, ZoneInfo):
            raise ValueError("Evaluation zone must be an IANA time zone")
        if (
            not isinstance(self.amount_threshold_usd, Decimal)
            or not self.amount_threshold_usd.is_finite()
            or self.amount_threshold_usd < 0
        ):
            raise ValueError("USD amount threshold must be finite and non-negative")
        for code, rate in self.currency_units_per_usd.items():
            if (
                code == "USD" or code not in _CURRENCY_CODES
                or not isinstance(rate, Decimal) or not rate.is_finite() or rate <= 0
            ):
                raise ValueError("Conversion rates require a non-USD ISO 4217 code and positive units per USD")


def _status(passes: bool) -> GateStatus:
    return GateStatus.PASS if passes else GateStatus.FAIL


def _complete(receipt: ReceiptExtraction) -> bool:
    return (
        (receipt.currency is None or receipt.currency in _CURRENCY_CODES)
        and receipt.total is not None
        and receipt.total >= 0
        and bool(receipt.line_items)
        and all(item.name is not None and item.name.strip() and item.line_total is not None for item in receipt.line_items)
    )


def _amount(receipt: ReceiptExtraction, baseline: SecondReading, settings: PostingSettings) -> GateStatus:
    currency = receipt.currency or baseline.currency
    if currency is None or receipt.total is None:
        return GateStatus.NOT_APPLICABLE
    rate = Decimal(1) if currency == "USD" else settings.currency_units_per_usd.get(currency)
    return _status(rate is not None and receipt.total <= settings.amount_threshold_usd * rate)


def _second_reader(receipt: ReceiptExtraction, baseline: SecondReading) -> GateStatus:
    """Fail on conflicting printed totals or currencies; one different OCR total does not block (ADR-0009)."""
    currencies_compared = receipt.currency is not None and baseline.currency is not None
    if baseline.conflicting_totals or (currencies_compared and receipt.currency != baseline.currency):
        return GateStatus.FAIL
    if baseline.total is not None:
        return GateStatus.PASS if baseline.total == receipt.total else GateStatus.NOT_APPLICABLE
    return GateStatus.PASS if currencies_compared else GateStatus.NOT_APPLICABLE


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
    gates = GateResults(
        arithmetic=extraction.arithmetic.status,
        completeness=_status(_complete(receipt)),
        date=GateStatus.NOT_APPLICABLE,
        amount=_amount(receipt, readings.second_reader, settings),
        second_reader=_second_reader(receipt, readings.second_reader),
    )
    reasons = gates.failed_reasons
    if extraction.retry_count and gates.arithmetic is GateStatus.PASS and not settings.retry_promotion_enabled:
        reasons = (*reasons, ReviewReason.PASSED_AFTER_RETRY)
    return Decision(
        outcome=DecisionOutcome.REVIEW if reasons else DecisionOutcome.AUTO_POSTED,
        gate_results=gates, retry_count=extraction.retry_count, reasons=reasons,
    )
