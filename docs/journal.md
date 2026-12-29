# Team Journal: ReceiptLens

## M2 work-record completeness

For each new session, record the active minutes for every member, including solo work, and link each member's verbatim AI-session export (or write `none`). The existing M1 entries record team start/end times and attendees but not individual active time or export paths. Those historical details are not reconstructed or inferred.

### 2026-12-29 - M2 dev evaluation prediction

**Prediction** (drafted before the run, 2026-12-29 20:22 UTC+02:00, AI-assisted; pending team confirmation):

| Run | Prediction | Basis |
| --- | --- | --- |
| `dev-slice` drift check | 19/20 exact totals | Luna read 20/20 in the [selection run](../eval/runs/model-selection-openai-dev-2026-12-26/metrics.json); the current prompt and validation path could cost one match. |
| `dev` Tesseract + regex baseline | 5% total exact match | The [train smoke test](m2-ai-component-checklist.md#7-set-up-this-machine-for-live-runs) found no totals on three receipts. That sample is small, so a near-zero match rate is an estimate, not a result. |
| `dev` uncompiled pipeline | 93% total exact match; 5% auto-post; mean model cost of USD 0.0012 per receipt; p95 end-to-end latency of 25 s | The full split is larger than the selection slice. Missing dates or currency markers can block auto-post even when the total is right. The [selection run](adr/0006-model-provider-low-cost-hosted-vlm.md#selection-results-2026-12-26) measured about USD 0.00064 per extraction and 9.87 s p95; the full pipeline adds OCR, retries, and category fallback. |

Expected top three review reasons, in order: `incomplete` (missing required fields), `arithmetic_failed` (the extracted amounts do not reconcile), and `passed_after_retry` (arithmetic recovered, but retry promotion is disabled). C1 is expected to be inconclusive because the dev labels do not have verified dates.

**Observed** (2026-12-29, frozen program `m2-contract` at `2d73e20`):

- The [drift check](../eval/runs/pipeline-dev-slice-2026-12-29-drift-check/metrics.json) matched the reference: 20/20 exact totals and the same returned model ID, `gpt-6-luna`.
- On the 100-receipt `dev` split, the [uncompiled pipeline](../eval/runs/pipeline-dev-2026-12-29-uncompiled/metrics.json) matched 97/98 labelled totals (99.0%). The [Tesseract + regex baseline](../eval/runs/baseline-dev-2026-12-29/metrics.json) matched 2/98 (2.0%). The [paired gain](../eval/runs/pipeline-dev-2026-12-29-uncompiled/compare-baseline-total.json) was 96.9 percentage points (95% CI: 92.9 to 100.0 points).
- The pipeline sent all 100 receipts to review. All 100 final extractions lacked a date, and 91 also lacked a currency. The most frequent review reasons were `incomplete` (100), `arithmetic_failed` (8), and `amount_over_threshold` (2). A receipt can have more than one reason.
- The field micro-F1 was 89.7%, the mean model cost was USD 0.000534 per receipt, and p95 latency was 12.85 s. C3-C7 passed under the contract. C2 failed. C1 was inconclusive because no receipts auto-posted and no dates had verified labels. C8 was report-only: nine receipts retried, and the exact-total score did not change.

**What I believed that was wrong:** The AI-assisted prediction underestimated total accuracy and overestimated the auto-post rate, cost, and latency. Correct totals did not lead to any auto-posts because the completeness check requires a date. `amount_over_threshold` was more frequent than the predicted `passed_after_retry` (2 versus 1).

### 2026-12-27 — M2 retry and fallback policy and AI critique

| Field      | Value |
| ---------- | ----- |
| Date       | 2026-12-27 (Sunday) |
| Start      | 16:45 |
| End        | 18:45 |
| Members    | Aviv, Ido |
| Member time (minutes) | Aviv: 120; Ido: 120; Gal: not reported |
| AI session exports | Aviv: [`history/2026-12-27-aviv-m2-critique.md`](../history/2026-12-27-aviv-m2-critique.md); Gal: not reported; Ido: not reported |
| Type       | meeting |

#### Planned
- Review the first versions of the DSPy signatures and the retry and fallback policy.
- Ask the agent to critique both first versions, then decide which findings to accept.

#### Achieved
- [x] Committed the first version of the [retry and fallback policy](m2-retry-fallback-policy.md) without agent help (commit `6b70139`).
- [x] Ran the agent critique with the handout prompts and recorded the numbered findings in [m2-signatures-policy-critique.md](m2-signatures-policy-critique.md): S1–S11 for the signatures and P1–P13 for the policy.
- [x] Accepted all findings and wrote the revised versions: [`services/ai/signatures_v2.py`](../services/ai/signatures_v2.py) with stub-LM tests in [`services/ai/tests/test_ai_signatures_v2.py`](../services/ai/tests/test_ai_signatures_v2.py), and the [v2 policy](m2-retry-fallback-policy-v2.md) (commit `47ba98c`).
- [x] Decided the six open choices and recorded them in [m2-first-versions.md](m2-first-versions.md#decisions). Added the OpenSpec change [`m2-format-repair`](../openspec/changes/m2-format-repair/proposal.md) for the one M1 requirement that decision 2 changes (commit `75c3daf`).

#### Blockers / Decisions
- Decision: the model normalizes numbers such as `85.000`. The model-selection scores must be checked again on `dev` with the new prompt.
- Decision: one format repair for each processing attempt, counted in its own `repair_count`, not in `retry_count`.
- Decision: a restart starts again from the first extraction call, with new retry and repair budgets.
- Decision: the arithmetic retry lists every broken check, with both sides and the tolerance.
- Decision: timeouts of 20 s (extraction), 10 s (category) and 15 s (OCR); no cost cap for each receipt; no new output values for the degradation modes.
- Open: is tax on CORD receipts inclusive or exclusive of the item prices? The answer affects the arithmetic gate.

#### Next
| Task | Owner | Target date |
| ---- | ----- | ----------- |
| Write a prediction, then count validation failures, arithmetic failures and missing currencies on `dev` | Team to assign | 2026-12-30 |
| Check the model-selection scores again on `dev` with the v2 extraction prompt | Team to assign | 2026-12-30 |
| Check whether CORD tax is inclusive or exclusive, and record the answer | Team to assign | 2026-12-30 |

### 2026-12-26 — M1 corrections F4 and F13, and first version of the DSPy signatures

| Field      | Value |
| ---------- | ----- |
| Date       | 2026-12-26 |
| Start      | 18:50 |
| End        | 21:00 |
| Members    | Aviv (solo, 18:50–19:40); Aviv and Ido (19:40–21:00) |
| Member time (minutes) | Aviv: 130 (50 solo from AI session timestamps + 80 with Ido); Ido: 80; Gal: not reported |
| AI session exports | Aviv: [`history/2026-12-26-aviv.md`](../history/2026-12-26-aviv.md); Gal: not reported; Ido: not reported |
| Type       | solo work, then meeting |

#### Planned
- Close M1 feedback F4 (model choice) and F13 (one term for the item table).
- Write the first version of the M2 DSPy signatures (Aviv and Ido).

#### Achieved
- [x] Compared OpenAI `gpt-6-luna` and `gpt-6.1-terra` on the 20-receipt CORD validation slice ([run](../eval/runs/model-selection-openai-dev-2026-12-26/metrics.json)). Both matched 20 of 20 totals. Luna cost about one eighth as much, so [ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md#selection-results-2026-12-26) selects Luna for extraction (commit `1e10381`).
- [x] Used "Item Category Map" in the categorization spec, glossary, design, proposal, tasks, ADR-0003, domain model and verifiability plan (commit `1e10381`). `openspec validate m1-receipt-ledger-requirements --strict` passes.
- [x] Added 20 unlabeled [category fallback cases](../eval/category-fallback/README.md) and a runner that refuses to run until every case has an adjudicated label.
- [x] Aviv and Ido wrote the first version of the DSPy signatures ([`services/ai/signatures.py`](../services/ai/signatures.py)) and their output contracts ([`services/ai/contracts.py`](../services/ai/contracts.py)), saved before the AI critique (commit `90c8d17`).
- [ ] Category fallback check — not done: the cases have no human labels yet.
- [ ] Snapshot rule — not confirmed: `gpt-6-luna` has no dated snapshot ID. The question for the instructor is in [ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md#snapshot-pinning-for-m2).

#### Blockers / Decisions
- Decision: `openai/gpt-6-luna` is the extraction model ([ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md)).
- Decision: "Item Category Map" is the one term. The source code `item_table` does not change.
- Blocker: M2 rule 4 requires a dated snapshot ID. Luna has none.
- Note: the selection run had no written prediction, because this rule started after the run.

#### Next
| Task | Owner | Target date |
| ---- | ----- | ----------- |
| Send the snapshot question to the instructor and record the answer in ADR-0006 | Aviv | 2026-12-28 |
| Label the 20 category cases independently (`label_a`, `label_b`) | Two members, team to assign | 2026-12-29 |
| Settle disagreements in `adjudicated_label` and record them here | Both labelers | 2026-12-30 |
| Write the prediction below, then run the category fallback check | Team to assign | 2026-12-30 |
| Add every member's minutes and AI export to each new entry | Each member | Every session |

**Prediction** (written before the run, <date> <time>, <member>):
Category fallback on 20 cases: correct ≈ __. Minimum to keep Luna (`--min-correct`): __. The most common mistakes will be: __, __.

**Observed** (after the run, link to eval/runs/...): not run yet.

### 2026-12-08 — Verifiability review and M1 requirement fixes

| Field   | Value                  |
|---------|------------------------|
| Date    | 2026-12-08             |
| Start   | 12:30                  |
| End     | 14:00                  |
| Members | Aviv, Gal (absent: Ido) |
| Type    | review                 |

#### Planned
- Review the previous session's action: document each spec requirement's claim and validation method in [verifiability.md](verifiability.md).
- Check verifiability.md against the specs and the M1 requirements, and fix the gaps found.

#### Achieved
- [x] Reviewed [verifiability.md](verifiability.md) against the five capability specs, the design and the M1 instructions; all 29 requirements were covered and titles matched.
- [x] Added the covered spec scenarios to each verifiability entry (52 scenarios in total).
- [x] Fixed the reference to the retry-strategy comparison, which pointed to text no longer in the journal; it now points to the proposal's scope decisions (verifiability.md and design.md, decision 5).
- [x] Added currency to the required fields in [ADR-0002](adr/0002-merchant-not-used.md) to match the completeness spec.
- [x] Applied the decisions below to the specs, [design](../openspec/changes/m1-receipt-ledger-requirements/design.md), [glossary](glossary.md) (new term: Base Currency) and verifiability.md. `openspec validate m1-receipt-ledger-requirements --strict` passes.
- [x] Documented the CORD v2 dataset version, checksums, `dev`/`test` split and sealing rule in [dataset.md](dataset.md), and the fetch-instead-of-commit decision in [ADR-0005](adr/0005-dataset-fetch-instead-of-repo-snapshot.md).
- [x] Exported the AI session histories into `history/`.

#### Blockers / Decisions
- Decision: when no subtotal is printed, the line-total sum takes its place in the arithmetic gate.
- Decision: a valid line item needs a non-empty name and a line total; quantity × unit price is checked only when both are printed. A valid date is a real calendar date, currency is an ISO 4217 code, and the total is a decimal of zero or more.
- Decision: the base currency is a user setting, default IDR.
- Decision: category confirmation adds only item names that had no match; existing mappings are never changed.
- Decision: new review reason codes `second_reader_mismatch` and `validation_failed`.
- Decision: draft thresholds — total exact match ≥ 90%, field-level F1 ≥ 85%, average model cost ≤ $0.01 per receipt, p95 upload-to-route latency ≤ 30 s (design, decision 9).
- Open: acceptable false-repair rate and minimum retry benefit (to be set in M2).
- Decision: fetch CORD v2 with a checksummed script instead of committing it (≈ 2.3 GB); `dev` = train + validation, `test` = test, sealed until W6 ([ADR-0005](adr/0005-dataset-fetch-instead-of-repo-snapshot.md)).
#### Next

| Task | Owner | Target date |
|------|-------|-------------|
| Commit and push to `milestone-1`, then submit the branch link | Gal | 8.12 |
Start the next session by reviewing this action.

### 2026-12-05 — Project glossary and ADR-0004

| Field   | Value          |
|---------|----------------|
| Date    | 2026-12-05     |
| Start   | 20:15          |
| End     | 21:45          |
| Members | Aviv, Ido      |
| Type    | meeting        |

#### Planned
- Review the previous session's actions: define the glossary and decide the ADR-0004 approach.

#### Achieved
- [x] Defined the [project glossary](glossary.md) and documented the accepted second-reader approach in [ADR-0004](adr/0004-second-reader-as-auto-post-signal.md) ([commit b0beb12](https://github.com/aviveli/ReceiptLens-Project/commit/b0beb12ea4d9f81bded877f1ca7dd359cabfdecd)).

#### Blockers / Decisions
- Use OCR total/date disagreements to trigger review; missing OCR values do not block auto-posting if the other rules pass ([ADR-0004](adr/0004-second-reader-as-auto-post-signal.md)).

#### Next

| Task | Owner | Target date |
|------|-------|-------------|
| Document each spec requirement's claim and validation method in [verifiability.md](verifiability.md) | Gal | 2026-12-08 |

Start the next session by reviewing this action.

### 2026-12-03 — OpenSpec requirements proposal

| Field   | Value                     |
|---------|---------------------------|
| Date    | 2026-12-03                |
| Start   | 16:30                     |
| End     | 18:45                     |
| Members | Aviv, Gal, Ido            |
| Type    | meeting   |

#### Planned
- Define the M1 scope, AI responsibilities, auto-post rules and categorization approach.

#### Achieved
- [x] Created the [OpenSpec proposal](../openspec/changes/m1-receipt-ledger-requirements/proposal.md) and [five capability specs](../openspec/changes/m1-receipt-ledger-requirements/specs/) covering extraction, auto-post, review, categorization and the ledger ([commit fbd98e2](https://github.com/aviveli/ReceiptLens-Project/commit/fbd98e2b6c8964817fcee6feab52cc3d3e5514ed)).
- [x] Discussed the project approach and documented decisions in [ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md), [ADR-0002](adr/0002-merchant-not-used.md) and [ADR-0003](adr/0003-categorization-item-table-with-llm-fallback.md).

#### Blockers / Decisions
- Excluded duplicate detection ([ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md)) and merchant data ([ADR-0002](adr/0002-merchant-not-used.md)).
- Chose item-table categorization with an LLM fallback ([ADR-0003](adr/0003-categorization-item-table-with-llm-fallback.md)); uncertain extraction results go to human review.

#### Next

| Task | Owner | Target date |
|------|-------|-------------|
| Define the project's glossary terms | Aviv and IDO | 2026-12-05 |
| Decide the second-reader approach in [ADR-0004](adr/0004-second-reader-as-auto-post-signal.md) | Aviv and Ido | 2026-12-05 |

Start the next session by reviewing this action.
