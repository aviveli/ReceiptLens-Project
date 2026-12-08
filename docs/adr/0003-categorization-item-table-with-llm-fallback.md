# ADR-0003: Categorization by item-name table, with an LLM fallback

- **Status:** Accepted
- **Date:** 2026-12-03
- **Milestone:** M1

## Context

Each receipt needs an expense category. We want to use an LLM only where it is needed. Our first design looked up the category by merchant, but merchant is not used (see [ADR-0002](0002-merchant-not-used.md)). CORD receipts do have detailed line items.

Options considered:

1. **LLM only:** every receipt costs one text-only LLM call that picks from a fixed list of categories. Simple, but every receipt uses tokens.
2. **Item-name table, then LLM:** a deterministic lookup from item name to category, with the LLM used only when the lookup has no match.
3. **The user picks the category:** rejected, because it gives no automation.

## Decision

We use **option 2**:

1. Normalize each line item's name (lowercase, strip punctuation and quantities).
2. Look up each normalized name in the item table.
3. The receipt's category is the category with the **largest share of spend** among the matched items.
4. If no item matches, call the LLM with the item names only, never the image. The LLM must return one category from the fixed list, validated against a schema. An invalid answer gives `UNCATEGORIZED`, and the receipt goes to review.
5. When a human confirms or corrects a category, the item names on that receipt are added to the table.

Every posting records `category_source` as `item_table`, `llm` or `none`.

## Consequences

- **Positive:** Fewer LLM calls, and the number falls as the table grows. Categorization is auditable because each category records its source.
- **Negative:** We have to maintain the table and its normalization rules. At first the table is empty or a small seed, so most receipts will go to the LLM.

## Fallback

If option 2 fails, we switch to **option 1 (LLM only)** and record the switch in a new ADR. The criteria for "fails" are **to be defined**. Candidates:

- category accuracy on the labelled set falls below option 1 by more than a margin we set
- the table's coverage stays below a minimum rate after an agreed number of receipts
