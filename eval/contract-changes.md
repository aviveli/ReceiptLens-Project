# Threshold contract amendments

Every change to [contract.yaml](contract.yaml) after the `m2-contract` tag is recorded here (Milestone 2, rule 1). A change made because the system missed a threshold says so openly. No threshold changes after `test` has been seen.

| Date | Threshold | Old → new | Reason | Evidence |
|---|---|---|---|---|
| 2026-12-29 | Posting eligibility; numerical thresholds unchanged | Require a date and check future dates and OCR date agreement → dates do not affect auto-post; OCR still checks totals | The frozen dev run posted 0/100 on CORD, where extraction returned no dates. The team removed date gating after this result. Keep date extraction and precision checks for dates that are posted. | [Frozen dev results](runs/pipeline-dev-2026-12-29-uncompiled/results.md) |
| 2026-12-29 | Posting eligibility and amount cap; claim thresholds unchanged | Require IDR and cap it at 500,000 → skip the cap if neither reader finds a currency. Otherwise apply a USD 200 cap with explicit conversion rates and route currency disagreements to review. | Missing currency limited the date-free replay to 7/100. The team chose an optional receipt currency, a USD 200 cap, and an evaluation rate of 18,473 IDR per USD. | [Frozen dev results](runs/pipeline-dev-2026-12-29-uncompiled/results.md) |
