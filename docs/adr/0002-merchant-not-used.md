# ADR-0002: Merchant is not used as a field

- **Status:** Accepted
- **Date:** 2026-12-03
- **Milestone:** M1

## Context

Real receipts usually show the merchant's name. It would be a natural input for categorization, duplicate detection and field completeness. However, our dataset, CORD v2, masks the merchant name. Any feature that depends on merchant would be impossible to evaluate on our data and would fail on most receipts.

## Decision

Merchant is not part of the domain model for now.

- The required fields for the completeness gate are **date, currency, total and line items**.
- Categorization does not use merchant (see [ADR-0003](0003-categorization-item-table-with-llm-fallback.md)).
- Duplicate detection was already excluded for the same reason (see [ADR-0001](0001-exclude-duplicate-detection-from-auto-post.md)).

## Consequences

- **Positive:** Every requirement that depends on fields can be evaluated on CORD.
- **Negative:** We lose a strong signal for categorization and for spotting duplicates. Users cannot filter or search by merchant.

## Revisit when

We have enough of our own receipts with unmasked merchant names.
