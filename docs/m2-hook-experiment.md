# M2 hook experiment: arithmetic retry (DRAFT)

**Status:** run on 2026-12-30. The agent recorded the measurements. The conclusion follows the team's decision in [ADR-0012](adr/0012-arithmetic-retry-off-by-default.md).

## Question and prediction

Does the arithmetic-guided retry buy more exact totals than reading each receipt once? The hypothesis and the numbers were [committed before the run](journal.md#2026-12-30---predictions-for-the-remaining-live-runs) (`d7356ec`): 96/98 totals and 83/100 auto-posts without retries, because retries fix few totals and a receipt that passes only after a retry still goes to review.

## Design

The same uncompiled program and 100 `dev` receipts: [0 retries](../eval/runs/pipeline-dev-2026-12-30-no-retry/metrics.json) against [at most 2 retries](../eval/runs/pipeline-dev-2026-12-29-usd200/metrics.json).

## Result

| Measure | 0 retries | 2 retries | Difference (95% paired CI) |
| --- | ---: | ---: | --- |
| Total exact match | 95/98 (96.9%) | 97/98 (99.0%) | +2.0 pp (0.0 to +5.1) |
| Auto-post rate | 82/100 | 83/100 | +1 pp (-2 to +5) |
| Model calls per receipt | 1.72 | 1.85 | +0.13 |
| p95 latency | 10.3 s | 11.9 s | +1.6 s |

**Verdict on C8:** the lower bound is 0, so the gain is not shown. C8 is report-only here, because only 9 receipts were retried and the contract needs 10.

## Reading the result

- The two runs are separate model calls. Only 71 of 100 first readings were identical, so part of the difference is model variation, not the retry.
- Two totals differ. On row 5 the retry run did retry and then read the correct total. On row 6 it did not retry at all, so that difference is model variation.
- The comparison inside one run has no such noise. There, retries fixed 1 total in the 29 December rerun (96 to 97 of 98), 0 in the frozen run, and 0 in the compiled run.
- Every retried receipt in the 2-retry run went to review.
- Cost is not compared, because cached input probably changed the price between runs. See the [evaluation report](m2-eval-report.md#4-optimization).

## What it changed

The team turned the retry off, because it gave little and cost extra calls. See [ADR-0012](adr/0012-arithmetic-retry-off-by-default.md). The experiment does not prove that the retry never helps, because only 9 receipts were retried.

**When keeping the retry would win.** The team turned it off because the gain was small for the cost. It would win if a larger sample, with at least 10 retried receipts, showed a gain in correct totals. It would also win if retried results could be auto-posted safely, because the retry would then save reviews. These are the conditions in [ADR-0012](adr/0012-arithmetic-retry-off-by-default.md#revisit-when).
