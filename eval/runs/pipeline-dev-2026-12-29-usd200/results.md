# Live M2 dev rerun: USD 200 posting policy

Program: `192acb2`. See the [run configuration](config.json), [metrics](metrics.json), and [per-receipt results](items.jsonl). This run uses the same 100 dev receipts and model ID as the [frozen run](../pipeline-dev-2026-12-29-uncompiled/results.md). The test split remains sealed.

| Metric | Frozen run | Live rerun |
| --- | ---: | ---: |
| Auto-post rate | 0/100 | 83/100 (95% CI: 74.5%-89.1%) |
| Exact totals | 97/98 (99.0%) | 97/98 (99.0%) |
| Field micro-F1 | 89.7% | 89.5% |
| Mean model cost per receipt | USD 0.000534 | USD 0.000334 |
| p95 end-to-end latency | 12.85 s | 11.90 s |

Coverage passed C2. Full auto-post precision (C1) remains inconclusive because not all posted fields have independent labels. The CORD-only checks matched all scored amounts on 71/83 posts (85.5%) and all scored amounts and item names on 50/83 (60.2%). Among auto-posts, row 69 had an incorrect total, and rows 29 and 49 had no reference total. These checks do not verify date or currency.

The amount cap did not apply to 76 of the 83 auto-posts because neither reader detected a currency. This is expected: the reviewed labels show no printed currency on 91 of 100 dev receipts. The other seven passed the USD 200 cap. The 17 reviews had eight arithmetic failures, seven incomplete extractions, one second-reader mismatch, and one receipt that passed only after a retry.

The main precision risk is in the posted values, not the currency rule. Twelve auto-posts had at least one scored amount that differed from the CORD labels, including the wrong total on row 69. Item names lowered the strict match to 50/83, but some name mismatches can be spelling or formatting differences. Review the 12 amount mismatches to decide which errors must block auto-post.

The [pre-run prediction](../../../docs/journal.md#2026-12-29---m2-dev-rerun-prediction-after-the-posting-amendment) estimated 82 auto-posts and 75 without a detected currency. The run exceeded both estimates by one. Mean cost and p95 latency were lower than predicted. Arithmetic failures were more common than incomplete extractions.
