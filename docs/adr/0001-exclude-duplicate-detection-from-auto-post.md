# ADR-0001: Exclude duplicate detection from the auto-post rules

- **Status:** Accepted
- **Date:** 2026-12-03
- **Milestone:** M1

## Context

The auto-post decision is a set of deterministic signals. A receipt is posted to the ledger automatically only if every signal passes. One candidate signal was duplicate detection, meant to stop the same receipt from being uploaded and posted twice.

A reliable duplicate key needs fields that identify a receipt, such as the receipt number and the merchant name. Our dataset, CORD v2, masks the receipt ID and the merchant name (for example, the restaurant's name). Without them, the remaining options are weak:

- **Merchant + date + total:** not available, because the merchant is masked. Date + total alone would produce many false matches.
- **Image content hash:** catches only a byte-identical re-upload of the same file. A second photo of the same paper receipt produces a different hash.

A duplicate signal that can't be built or evaluated on our data can't be verified. It would also reduce the auto-post rate with no measured benefit. Duplicate detection is not one of the five current auto-post gates; the second-reader agreement gate is included separately under ADR-0004.

## Decision

Duplicate detection is **not** one of the auto-post signals for now. The five current signals are:

- arithmetic closure
- field completeness
- no future date
- amount below the user's threshold
- agreement with the independent second reader when it returns a value; no result is not applicable

## Consequences

- **Positive:** Every current auto-post signal can be built and measured. The second-reader gate fails on a found-value disagreement; a missing OCR value does not block posting.
- **Negative:** If the same receipt is uploaded twice, it can be posted twice. Users have to catch duplicates themselves.
- **Divergence:** The course's P1 description lists "duplicate detection by content hash" as a deterministic component. This ADR records why we leave it out for now.

## Revisit when

We have collected enough of our own receipts with unmasked receipt IDs and merchant names, and a measured duplicate policy shows an acceptable false-match rate and a useful reduction in duplicate postings. At that point, reconsider adding a duplicate signal, which would send a matching receipt to review rather than reject it.
