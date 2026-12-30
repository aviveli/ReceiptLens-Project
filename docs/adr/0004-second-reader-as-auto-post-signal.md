# ADR-0004: Use an independent OCR second reader as an auto-post signal

- **Status:** Accepted. [ADR-0009](0009-second-reader-blocks-on-conflicting-totals.md) proposes to replace rule 4 for the total
- **Date:** 2026-12-05
- **Milestone:** M1

## Context

Arithmetic closure checks whether the extracted numbers are consistent, not whether they match the receipt. A VLM can extract incorrect values that still satisfy every arithmetic constraint.

An independent OCR reader can provide an additional check on the total and date. Tesseract plus regex does not use the VLM's output, but it may fail to find either value on faded or difficult receipt images.

Options considered:

1. **Use OCR only as an offline evaluation baseline:** simpler posting rules, but no independent check on individual receipts before posting.
2. **Use OCR as a gate and require both values:** stronger coverage, but every missing OCR value forces review, reducing the auto-post rate.
3. **Use OCR as a gate when values are found:** disagreements force review, while missing values do not block posting.

## Decision

We use **option 3**:

1. For every receipt, independently read the total and date with Tesseract plus regex, without using the VLM's extraction as input.
2. Store each OCR value, or mark it as not found, alongside the VLM extraction.
3. Compare found values after the same deterministic normalization used for VLM values.
4. If any found total or date differs from the VLM's value, fail the second-reader gate and route the receipt to review.
5. If only one value is found, compare that value; the missing value does not block posting.
6. If neither value is found, mark the gate as not applicable. The receipt remains eligible for auto-post only if the other gates and the retry-promotion rule allow it.

Tesseract is a **non-generative OCR baseline**, not a guarantee of non-AI processing. Neither OCR nor VLM confidence scores decide whether a receipt is posted.

## Consequences

- **Positive:** An independent disagreement can catch extraction errors that arithmetic checks alone cannot detect.
- **Positive:** Missing OCR values do not force otherwise eligible receipts into review, and the second reader adds no model-token cost.
- **Negative:** Incorrect OCR values can cause unnecessary reviews.
- **Negative:** When neither value is found, a receipt can be auto-posted without independent confirmation. Agreement also does not guarantee correctness, because both readers can make the same mistake.
- **Operational:** OCR adds processing cost and latency. Stored results and gate outcomes make its effect auditable.

## Revisit when

Development-set evaluation shows that OCR disagreements mostly cause unnecessary reviews, or that receipts without OCR confirmation have unacceptable auto-post precision. Reconsider requiring OCR coverage or using the second reader only offline, and record any change in a new ADR.
