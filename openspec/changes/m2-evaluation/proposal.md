# Proposal

## Why

M1 described quality targets but not how the AI component is evaluated. Milestone 2 added a frozen threshold contract, a harness, human labels, and regression and red-team sets. The measurements then changed two M1 requirements. This change records both.

## What Changes

- **New capability `evaluation`:** the threshold contract, three-result verdicts, reproducible runs, a single `test` run, the regression gate, the red-team set, human labels and judge calibration.
- **Auto-post targets:** the values that decide acceptance are 90% precision and 45% rate. The M1 targets of 98% and 60% stay as planning targets ([ADR-0008](../../../docs/adr/0008-threshold-derivation.md)).
- **Arithmetic retry:** the default maximum is 0 ([ADR-0012](../../../docs/adr/0012-arithmetic-retry-off-by-default.md)).

## M1 requirements and M2

| Capability | Changed in M2 | Unchanged on purpose |
| --- | --- | --- |
| Receipt extraction | *Validate extraction output* ([format repair](../m2-format-repair/proposal.md)); *Independent second reader* ([conflicting totals](../m2-conflicting-totals/proposal.md)); *Arithmetic retry* (this change) | *Accept receipt images*; *Structured extraction output*; *Treat receipt content as untrusted*; *Receipt status lifecycle*; *Processing failures*; *Processing cost and latency targets* |
| Auto-post decision | *Second-reader agreement gate* ([conflicting totals](../m2-conflicting-totals/proposal.md)); *Auto-post quality and coverage targets* (this change); *Field completeness gate*, *Date does not affect auto-post* and *User amount threshold gate* (edited in the M1 change on 2026-12-29, see the [amendments](../../../eval/contract-changes.md)) | *Auto-post only when every gate passes*; *Record the reasons for each decision*; *Arithmetic closure gate*; *Retried results go to review until promoted*; *Promote retry results* |
| Expense categorization | *Fixed category list*; *Item Category Map first*; *LLM fallback* ([category list v2](../m2-category-list-v2/proposal.md)) | *Categorization does not block posting*; *Learn from human confirmation*; *Measure LLM usage* |
| Review queue | – | All. M2 does not build the queue. |
| Expense ledger | – | All. M2 does not build the ledger. |

The last column was recorded at Gal's request on 2026-12-30. The review queue and the ledger are outside M2. For the other requirements, no M2 result led the team to change the behavior. Promotion of retried results stays off, as [ADR-0009](../../../docs/adr/0009-second-reader-blocks-on-conflicting-totals.md) requires.

## Impact

- Specs: evaluation (new), auto-post-decision, receipt-extraction.
- Code: [`eval/harness/`](../../../eval/harness/), [`eval/judge/`](../../../eval/judge/), and the default of `max_retries`.
- Archive order: archive `m1-receipt-ledger-requirements` first, because this change modifies its requirements.
