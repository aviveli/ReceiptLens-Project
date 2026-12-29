# Frozen M2 dev evaluation results

Run date: 2026-12-29. Frozen program: `m2-contract` at `2d73e20`. See the [pre-run prediction](../../../docs/journal.md#2026-12-29---m2-dev-evaluation-prediction).

| Measurement | Observed |
| --- | --- |
| [Drift check](../pipeline-dev-slice-2026-12-29-drift-check/metrics.json) | 20/20 exact totals and the same model ID, `gpt-6-luna`. |
| [Pipeline](metrics.json) | 97/98 labeled totals correct (99.0%). Field micro-F1: 89.7%. |
| [Tesseract + regex](../baseline-dev-2026-12-29/metrics.json) | 2/98 labeled totals correct (2.0%). |
| [Paired gain](compare-baseline-total.json) | 96.9 percentage points (95% CI: 92.9 to 100.0). |
| Cost and latency | Mean model cost: USD 0.000534 per receipt. p95 latency: 12.85 s. |
| Auto-post | 0/100. All extractions lacked dates. Of those, 91 also lacked a currency. |

C3-C7 passed. C2 failed. C1 was inconclusive because there were no auto-posts. C8 was report-only: nine receipts retried and the exact-total score did not change.

The prediction underestimated total accuracy and overestimated the auto-post rate, cost, and latency. The leading review reasons were `incomplete` (100), `arithmetic_failed` (8), and `amount_over_threshold` (2). The prediction had `passed_after_retry` in third place, but it occurred once.

With only date gating removed, applying the revised rules to the saved outputs made 7/100 receipts eligible. Missing currency was the main remaining blocker.

After the [currency and amount-cap amendment](../../contract-changes.md), fresh local OCR and the same saved model outputs made 82/100 receipts eligible. Of those, 75 had no detected currency, so the USD 200 cap did not apply. This replay measures eligibility, not auto-post precision. It does not replace the frozen live run.
