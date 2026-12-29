"""Run the receipt component and return the records needed for posting or review."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from time import sleep

from services.ai.arithmetic import ZERO
from services.ai.categorization import CategorizationResult, CategoryClassifier, categorize
from services.ai.contracts import Decision, ExpenseCategory
from services.ai.extraction import BaselineReader, ReceiptExtractor, ReceiptReadings, read_receipt
from services.ai.gates import PostingSettings, evaluate


@dataclass(frozen=True)
class PipelineResult:
    readings: ReceiptReadings
    decision: Decision
    categorization: CategorizationResult


def process_receipt(
    image: bytes,
    *,
    upload_time: datetime,
    extractor: ReceiptExtractor,
    baseline: BaselineReader,
    classifier: CategoryClassifier,
    item_category_map: Mapping[str, ExpenseCategory],
    settings: PostingSettings | None = None,
    max_retries: int = 2,
    max_call_attempts: int = 2,
    tolerance: Decimal = ZERO,
    wait: Callable[[float], None] = sleep,
) -> PipelineResult:
    if upload_time.utcoffset() is None:
        raise ValueError("Upload time must be timezone-aware")
    settings = settings if settings is not None else PostingSettings()
    readings = read_receipt(
        image, extractor, baseline, max_retries=max_retries, max_call_attempts=max_call_attempts,
        tolerance=tolerance, wait=wait,
    )
    decision = evaluate(readings, settings, upload_time=upload_time)
    categorization = categorize(
        readings.extraction.final, item_category_map, classifier, max_call_attempts=max_call_attempts, wait=wait,
    )
    return PipelineResult(readings, decision, categorization)
