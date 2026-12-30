# ADR-0012: Turn the arithmetic retry off by default

- **Status:** Accepted, decided by the team on 2026-12-30 (reported by Gal)
- **Date:** 2026-12-30
- **Milestone:** M2

## Context

The arithmetic retry is the project's architectural hook: when the amounts do not add up, the system asks the model to read the image again. The [hook experiment](../m2-hook-experiment.md) measured it on 100 `dev` receipts:

- In the run with 2 retries, 9 receipts were retried. The retry fixed 1 total (96 to 97 of 98). The 95% interval for the gain starts at 0, so no gain is shown.
- All 9 retried receipts went to review, so the retry saved no reviews.
- A separate run without retries read 95 of 98 totals and auto-posted 82 of 100, against 97 and 83. At least one of the two different totals comes from model variation.

Options considered:

1. **0 retries:** cheapest and simplest; an arithmetic failure goes straight to review.
2. **At most 2 retries (M1 design):** sometimes gives the reviewer a better suggestion, at the cost of more calls and time.
3. **Retries, and auto-post when a retry closes:** could save reviews, but a false fix could be posted. [ADR-0009](0009-second-reader-blocks-on-conflicting-totals.md) removed the independent check for that case.

## Decision

We use **option 1**. In Gal's words: "we dont get much and it costs money for nothing." The default is 0 in the pipeline, the harness and the contract. The code stays, so that the experiment can be repeated with `--max-retries 2`.

The arithmetic gate itself does not change. It still sends amounts that do not add up to review.

## Consequences

- **Positive:** fewer model calls and shorter waiting time on difficult receipts.
- **Negative:** the reviewer sees the first reading only. In the experiment, 1 of 9 retried receipts would have shown a wrong total instead of the correct one.
- **Negative:** claim C8 (the retry improves totals) is no longer a property of the submitted system. It is reported from the experiment as not shown.
- **Evidence limit:** 9 retried receipts are too few to show that the retry has no effect.

## Revisit when

A larger sample has at least 10 retried receipts and shows a gain, or retried results may be auto-posted safely.
