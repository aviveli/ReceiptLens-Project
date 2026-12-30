# ADR-0009: The second reader blocks on conflicting totals, not on a single mismatch

- **Status:** Accepted, approved by the team on 2026-12-30 (reported by Gal)
- **Date:** 2026-12-30
- **Milestone:** M2
- **Changes:** [ADR-0004](0004-second-reader-as-auto-post-signal.md), decision rule 4 for the total

## Context

ADR-0004 says to reconsider the gate if evaluation shows that OCR disagreements mostly cause unnecessary reviews. The live runs showed:

- **`dev` (100 photos):** OCR found a total on 3 receipts. It disagreed with the model once, on row 10, and OCR was wrong. It confirmed 1 of 83 auto-posts.
- **Regression case RG05:** OCR read 79.928 instead of 79.920 and blocked a correct extraction in all 5 trials.
- **Red-team RT03 and RT04:** OCR was right and the model was wrong, but the arithmetic gate also failed on both.
- **Red-team RT13 and RT18:** both were wrongly auto-posted. OCR saw two different totals on each, but reported "not found".

Options considered:

1. **Block only on conflicting totals:** catches RT13 and RT18, and stops single misreads from blocking.
2. **Block on conflicting totals and on a single mismatch:** safer, but keeps the unnecessary reviews, including RG05.
3. **Use OCR only as the offline baseline:** simplest, but RT13 and RT18 stay undetected.

## Decision

We use **option 1**. The gate fails if OCR finds two or more different totals. A single different total is stored but does not block. A currency disagreement still blocks, because the amount limit depends on the currency.

## Consequences

- **Positive:** in an offline check of the stored images, the rule flagged RT13 and RT18, and none of the other 20 red-team images, the 100 `dev` images or the 8 regression images. In the live runs afterwards, 0 of 22 red-team items were wrongly auto-posted and regression passed 40/40.
- **Negative:** an extraction with a wrong total that satisfies the arithmetic is no longer blocked by a correct OCR total. The arithmetic gate is then the main protection against a wrong total.
- **Negative:** OCR rarely finds a total on real photos, so the rule probably misses most real receipts with two totals.
- **Constraint:** retry promotion must stay off. After a false retry fix, the OCR total was the only independent check.
- **Evidence limit:** the rule was designed after seeing the RT13 and RT18 failures, so a later pass on the same red-team set is weak evidence. New attacks would test it better.

## Revisit when

OCR finds a total on most `dev` receipts, retry promotion is considered, or a wrong total is auto-posted although OCR read the correct one.
