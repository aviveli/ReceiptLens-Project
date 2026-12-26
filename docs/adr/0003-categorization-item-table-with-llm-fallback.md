# ADR-0003: Categorization with the Item Category Map and an LLM fallback

- **Status:** Accepted
- **Date:** 2026-12-03
- **Milestone:** M1

## Context

Each receipt needs an expense category. We want to use an LLM only where it is needed. Our first design looked up the category by merchant, but merchant is not used (see [ADR-0002](0002-merchant-not-used.md)). CORD receipts do have detailed line items.

Options considered:

1. **LLM only:** every receipt costs one text-only LLM call that picks from a fixed list of categories. Simple, but every receipt uses tokens.
2. **Item Category Map, then LLM:** look up the item name in the map. Call the LLM only if no item matches.
3. **The user picks the category:** rejected, because it gives no automation.

## Decision

We use **option 2**:

1. Normalize each line item's name: lowercase it, strip punctuation, size and quantity markers (such as `(L)` and `2x`), and collapse whitespace.
2. Look up each normalized name in the Item Category Map.
3. If at least one item matches, choose the category with the **largest summed spend among matched items**; break ties by the fixed category-list order. Do not call the LLM in this case.
4. If no item matches, call the LLM with the item names and fixed category list only, never the image. Validate the response against the category schema. An invalid response or failed call gives `UNCATEGORIZED` with source `none`; it flags the category for confirmation but does not block amount posting.
5. When a human confirms or corrects a category, add normalized names only when they are not already mapped. Leave conflicting mappings unchanged and report the conflict.

Every assignment and posting records `category_source` as `item_table`, `llm` or `none`. The behavior matches the [expense-categorization spec](../../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md).

## Consequences

- **Positive:** The system makes fewer LLM calls as the Item Category Map gains entries. The source for each category assignment supports audits.
- **Negative:** The team must maintain the Item Category Map and its normalization rules. If the map has few or no initial entries, most receipts use the LLM fallback.

## Fallback

If option 2 fails, we switch to **option 1 (LLM only)** and record the switch in a new ADR. The criteria for "fails" are **to be defined**. Candidates:

- category accuracy on the labelled set falls below option 1 by more than a margin we set
- Item Category Map coverage stays below a minimum rate after an agreed number of receipts
