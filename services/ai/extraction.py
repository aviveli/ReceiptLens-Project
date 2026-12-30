"""Receipt-reading ports, attempt records, and bounded recovery."""

from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import date as CalendarDate
from decimal import Decimal
from enum import StrEnum
from time import sleep
from typing import Callable, Generic, Protocol, TypeVar

from services.ai.arithmetic import ZERO, ArithmeticResult, check_arithmetic
from services.ai.contracts import ReceiptExtraction, ReviewReason

_Value = TypeVar("_Value")


class CallKind(StrEnum):
    EXTRACT = "extract"
    REPAIR = "repair"
    RETRY = "retry"


@dataclass(frozen=True)
class CallAttempt:
    retry_index: int = 0
    repair_index: int = 0
    call_attempt: int = 1


_CALL_ATTEMPT = ContextVar("receiptlens_call_attempt", default=CallAttempt())


def current_call_attempt() -> CallAttempt:
    return _CALL_ATTEMPT.get()


@dataclass(frozen=True)
class ReadingFailure:
    reason: ReviewReason
    message: str
    validation_errors: str | None = None
    retry_delay: float | None = None


@dataclass(frozen=True)
class ModelReading(Generic[_Value]):
    result: _Value | ReadingFailure
    raw_response: str | None = None
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


class ReceiptExtractor(Protocol):
    def read(self, image: bytes, kind: CallKind, hint: str | None) -> ModelReading[ReceiptExtraction]: ...


@dataclass(frozen=True)
class ExtractionAttempt:
    kind: CallKind
    retry_index: int
    call_attempt: int
    hint: str | None
    reading: ModelReading[ReceiptExtraction]


@dataclass(frozen=True)
class ExtractionResult:
    original: ReceiptExtraction | None
    final: ReceiptExtraction | None
    arithmetic: ArithmeticResult | None
    attempts: tuple[ExtractionAttempt, ...]
    retry_count: int
    repair_count: int
    failure: ReadingFailure | None


@dataclass(frozen=True)
class SecondReading:
    total: Decimal | None = None
    date: CalendarDate | None = None
    ocr_error: str | None = None
    currency: str | None = None
    conflicting_totals: tuple[Decimal, ...] = ()


class BaselineReader(Protocol):
    def read(self, image: bytes) -> SecondReading: ...


@dataclass(frozen=True)
class ReceiptReadings:
    extraction: ExtractionResult
    second_reader: SecondReading


def call_with_attempts(
    request: Callable[[], ModelReading[_Value]],
    *,
    max_call_attempts: int,
    wait: Callable[[float], None],
    retry_index: int = 0,
    repair_index: int = 0,
) -> tuple[ModelReading[_Value], ...]:
    if type(max_call_attempts) is not int or max_call_attempts < 1:
        raise ValueError("max_call_attempts must be a positive integer")
    readings = []
    for attempt in range(1, max_call_attempts + 1):
        token = _CALL_ATTEMPT.set(CallAttempt(retry_index, repair_index, attempt))
        try:
            reading = request()
        finally:
            _CALL_ATTEMPT.reset(token)
        readings.append(reading)
        failure = reading.result
        if not isinstance(failure, ReadingFailure) or failure.retry_delay is None or attempt == max_call_attempts:
            break
        wait(failure.retry_delay)
    return tuple(readings)


def _amounts(receipt: ReceiptExtraction) -> tuple[object, ...]:
    return (
        receipt.subtotal, receipt.tax, receipt.service_charge, receipt.discount, receipt.total,
        tuple((item.quantity, item.unit_price, item.line_total) for item in receipt.line_items),
    )


def extract_with_retries(
    image: bytes,
    extractor: ReceiptExtractor,
    *,
    max_retries: int = 0,
    max_call_attempts: int = 2,
    tolerance: Decimal = ZERO,
    wait: Callable[[float], None] = sleep,
) -> ExtractionResult:
    if type(max_retries) is not int or max_retries < 0:
        raise ValueError("max_retries must be a non-negative integer")
    if not tolerance.is_finite() or tolerance < ZERO:
        raise ValueError("Arithmetic tolerance must be finite and non-negative")
    attempts: list[ExtractionAttempt] = []
    retry_count = repair_count = 0

    def call(kind: CallKind, hint: str | None) -> ReceiptExtraction | ReadingFailure:
        readings = call_with_attempts(
            lambda: extractor.read(image, kind, hint), max_call_attempts=max_call_attempts, wait=wait,
            retry_index=retry_count, repair_index=repair_count if kind is CallKind.REPAIR else 0,
        )
        attempts.extend(
            ExtractionAttempt(kind, retry_count, index, reading=reading, hint=hint)
            for index, reading in enumerate(readings, 1)
        )
        result = readings[-1].result
        if isinstance(result, ReadingFailure) and result.retry_delay is not None:
            return ReadingFailure(result.reason, f"{result.message} after {len(readings)} attempts")
        return result

    def read_and_repair(kind: CallKind, hint: str | None = None) -> ReceiptExtraction | ReadingFailure:
        nonlocal repair_count
        result = call(kind, hint)
        if isinstance(result, ReadingFailure) and result.validation_errors and repair_count == 0:
            repair_count += 1
            repair = call(CallKind.REPAIR, result.validation_errors)
            if isinstance(repair, ReadingFailure):
                return ReadingFailure(repair.reason, f"Format repair failed: {repair.message}")
            return repair
        return result

    first = read_and_repair(CallKind.EXTRACT)
    if isinstance(first, ReadingFailure):
        return ExtractionResult(None, None, None, tuple(attempts), retry_count, repair_count, first)

    current = first
    arithmetic = check_arithmetic(current, tolerance)
    failure = None
    while arithmetic.mismatches and not arithmetic.missing_fields and retry_count < max_retries:
        retry_count += 1
        revised = read_and_repair(CallKind.RETRY, arithmetic.retry_hint())
        if isinstance(revised, ReadingFailure):
            failure = revised
            break
        unchanged = _amounts(revised) == _amounts(current)
        current = revised
        arithmetic = check_arithmetic(current, tolerance)
        if unchanged:
            break

    return ExtractionResult(first, current, arithmetic, tuple(attempts), retry_count, repair_count, failure)


def read_receipt(
    image: bytes,
    extractor: ReceiptExtractor,
    baseline: BaselineReader,
    *,
    max_retries: int = 0,
    max_call_attempts: int = 2,
    tolerance: Decimal = ZERO,
    wait: Callable[[float], None] = sleep,
) -> ReceiptReadings:
    """Read the same image on both paths without choosing a posting outcome."""
    with ThreadPoolExecutor(max_workers=1) as pool:
        second_reader = pool.submit(baseline.read, image)
        extraction = extract_with_retries(
            image, extractor, max_retries=max_retries, max_call_attempts=max_call_attempts, tolerance=tolerance, wait=wait,
        )
        return ReceiptReadings(extraction, second_reader.result())
