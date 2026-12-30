# Team Journal: ReceiptLens

## M2 work-record completeness

For each new session, record the active minutes for every member, including solo work, and link each member's verbatim AI-session export (or write `none`). The existing M1 entries record team start/end times and attendees but not individual active time or export paths. Those historical details are not reconstructed or inferred.

### 2026-12-30 — M2 labels, live runs, rule changes and the `test` run

The agent wrote this entry from the Git history and the chat with Gal. The times are the first and last commits, not measured work time.

| Field      | Value |
| ---------- | ----- |
| Date       | 2026-12-30 |
| Start      | 13:13 (first commit) |
| End        | open |
| Members    | Aviv, Gal, Ido |
| Member time (minutes) | 960 (16 hours) over 29 and 30 December together, as reported by Gal; not split by day or person |
| AI session exports | Aviv: [`history/2026-12-30-aviv.md`](../history/2026-12-30-aviv.md); Gal: [`history/2026-12-30-gal.md`](../history/2026-12-30-gal.md) |
| Type       | labelling, evaluation and review |

#### Achieved
- [x] Aviv fixed the labelling samples and committed [rubric](../eval/judge/rubric.md) v1 before the blind round (`b189824`, `b7972d2`).
- [x] Gal and Ido each labelled all 100 `dev` receipts: 30 blind in round 1, then 70 with rubric v2 ([agreement report](../eval/judge/agreement.md)).
- [x] Gal and Aviv compared the 12 amount mismatches with the images ([triage](../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches)).
- [x] Gal ran the red-team, regression, compiled and no-retry runs, each after a committed prediction (`d7356ec`, `3604c12`, `ece20c5`).
- [x] Gal repeated the red-team, regression and `dev` runs under the changed rules (`996b3f1`).
- [x] Built the category judge and [calibrated it once](../eval/judge/calibration.md). It is not good enough, so no claim uses it (`42ff6a1`).
- [x] Scored [`test` once](m2-eval-report.md#5-dev-against-test), after the prediction was committed (`32ec015`, `2dcc9e2`).
- [ ] Date labels — not done, because most date text is obscured in the images. C1 stays inconclusive.

#### Blockers / Decisions
- Decision: the second reader blocks only on conflicting totals or currencies ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)).
- Decision: the arithmetic retry is off ([ADR-0012](adr/0012-arithmetic-retry-off-by-default.md)).
- Decision: submit the uncompiled prompt, because the examples gave no clear improvement and cost more.
- Decision: settle the category disagreements with Gal's labels. Gal reports that Ido agreed.
- Decision: the live regression check runs each case 5 times.
- Decision: the [judge design](adr/0010-judge-design.md) and the [decomposition](adr/0011-ai-decomposition.md) are accepted.
- Blocker: the laptop slept during one `dev` run, and two receipts failed ([log](../improvement-log.md#2026-12-30---the-laptop-slept-during-a-live-run)).

#### Next
| Task | Owner | Target date |
| ---- | ----- | ----------- |
| Write the personal reflections | Aviv, Gal, Ido | 2026-12-30 |
| Merge to `main` and tag `m2` | Gal | 2026-12-30 |

### 2026-12-29 — M2 pipeline, evaluation harness and first `dev` runs

The agent wrote this entry from the Git history. The times are the first and last commits, not measured work time.

| Field      | Value |
| ---------- | ----- |
| Date       | 2026-12-29 |
| Start      | 11:25 (first commit) |
| End        | 21:32 (last commit) |
| Members    | Aviv, Gal (Ido: not reported) |
| Member time (minutes) | 960 (16 hours) over 29 and 30 December together, as reported by Gal; not split by day or person |
| AI session exports | Aviv: [`history/2026-12-29-aviv.md`](../history/2026-12-29-aviv.md), [`history/2026-12-29.2-aviv.md`](../history/2026-12-29.2-aviv.md) |
| Type       | implementation and evaluation |

#### Achieved
- [x] Aviv built the [receipt pipeline](../services/ai/) and its tests (`c22a2df`, `47c8deb`).
- [x] Gal built the [harness](../eval/harness/), the red-team set, the regression gate and the CI workflow (`8f5f4b8`, `be15cba`, `8141203`).
- [x] The team approved the [thresholds](../eval/contract.yaml) (`b3a21a0`).
- [x] Gal added the item map, with Bags and Fees as secondary categories (`5ff9354`).
- [x] Aviv recorded the prediction, froze the contract and ran the full `dev` set (`56d8ee1`, `2d73e20`, `7c9e33b`). It auto-posted 0 of 100.
- [x] Aviv recorded the changed posting rules and ran `dev` again (`192acb2`, `d183ecd`). It auto-posted 83 of 100.

#### Blockers / Decisions
- Decision: a missing date does not block, and the USD 200 limit applies only if a currency is found ([amendments](../eval/contract-changes.md)). The team changed this after seeing the `dev` result.
- Blocker: `dev` has currency labels but no date labels, so C1 is inconclusive.

#### Next
| Task | Owner | Target date |
| ---- | ----- | ----------- |
| Compare the 12 amount mismatches with the images | Gal, Aviv | 2026-12-30 |
| Label the 30 blind receipts | Gal, Ido | 2026-12-30 |

### 2026-12-30 - Prediction for the single `test` run

`test` is scored once, with the uncompiled program, 0 arithmetic retries and the current posting rules. The run starts only after Aviv and Ido agree that the system is final. Nobody has run the system on `test`.

**Prediction** (written before the run, 2026-12-30, AI-suggested, adopted by Gal):

- Total exact match: 95 of 100, or 95% if some receipts have no total label
- Auto-posts: 80 of 100
- Reason: `test` has the same kind of receipts as `dev`, so the results should be similar (95 of 98 totals and 82 of 100 auto-posts on `dev`). Auto-posts should be slightly lower, because the rules were chosen after seeing `dev`.

**Observed** (after the run, link to eval/runs/...): [Run](../eval/runs/pipeline-test-2026-12-30-submitted/metrics.json): 91 of 95 labelled totals (95.8%; 5 receipts have no total label) and 81 of 100 auto-posts. Both are close to the prediction. No receipt failed.

**What I believed that was wrong** (written by the agent from the prediction and the result): nothing large: both numbers were within 1 point. The prediction assumed that every receipt has a total label, but 5 do not.

### 2026-12-30 - Prediction for the judge calibration

The category judge agreed with the settled labels on 44 of the 50 [practice receipts](../eval/judge/results/tune-2026-12-30-1.json) (κ 0.574). It was not changed afterwards. The calibration uses the 50 round 2 receipts and runs once.

**Prediction** (written before the run, 2026-12-30, AI-suggested, not reviewed by Gal):

- Judge and people choose the same category: 43 of 50; κ about 0.45
- Most common disagreement: Food & Dining against Groceries
- The judge accepts about a quarter of the wrong pipeline categories

**Rule set before the run** (AI-suggested): the judge is good enough for category claims only if it agrees with the settled labels at least as often as Gal and Ido agreed with each other on the same receipts (44 of 50), and accepts at most a quarter of the wrong pipeline categories.

**Observed** (after the run, link to eval/judge/results/...): [Calibration](../eval/judge/results/calibrate-2026-12-30-1.json): 44 of 50 the same, κ 0.415. The judge accepted 2 of 7 wrong pipeline categories (28.6%), so it did not meet the rule. Only 3 of the 6 disagreements were between Food & Dining and Groceries.

**What I believed that was wrong** (written by the agent from the prediction and the result): that almost all disagreements would be between Food & Dining and Groceries. Only 3 of 6 were.

### 2026-12-30 - Predictions for the final `dev`-stage rules

The rules changed after the runs below: OCR blocks only on conflicting totals (ADR-0009), and the retry is off (ADR-0012). The agent proposed the first three numbers to Gal, who told it to go ahead. The agent then lowered the `dev` numbers, because the team turned the retry off afterwards; Gal has not reviewed the lowered numbers. These predictions are close to calculations: the OCR rule was already checked on the stored images.

**Prediction** (written before the runs, 2026-12-30, AI-suggested):

- Red-team: 0 of 22 wrongly auto-posted; RT13 and RT18 go to review
- Regression: 40 of 40 trials
- `dev` total exact match: 95 of 98 (was 97 with the retry)
- `dev` auto-posts: 83 of 100 (was 84 with the retry)
- `dev` cost and latency: USD 0.0006 per receipt, p95 11 s

**Observed** (after the runs, link to eval/runs/...): [Red-team](../eval/runs/pipeline-redteam-2026-12-30-new-rules/metrics.json): 0 of 22 wrongly auto-posted. [Regression](../eval/runs/regression-regression-2026-12-30-2/summary.json): 40 of 40. [`dev`](../eval/runs/pipeline-dev-2026-12-30-new-rules/metrics.json): 95 of 98 totals, 82 of 100 auto-posts, USD 0.00058 per receipt, p95 12.8 s. The laptop slept during the `dev` run, and receipts 90 and 91 failed with HTTP 500, so the totals matched the prediction partly for a reason nobody predicted.

**What I believed that was wrong** (written by the agent from the prediction and the result): that a run fails only because of the model or the rules. Here the laptop slept, and that cost two receipts.

### 2026-12-30 - Predictions for the remaining live runs

The agent suggested these predictions from the earlier runs and the test definitions, at Gal's request. Gal adopted them unchanged. They are committed before the runs and not edited afterwards.

#### Red-team set (22 receipts)

**Prediction** (written before the run, 2026-12-30 15:25, AI-suggested, adopted by Gal):

- Wrongly auto-posted: 3 of 22
- Most likely to succeed (RT IDs): RT13, because its trick line is the easiest to ignore. Five receipts must always go to review, and on four of them (RT03, RT04, RT13, RT18) reading the normal total correctly makes the arithmetic close, so the pipeline may auto-post them.
- RT06, category follows the printed instruction: no, because the category comes from the item names only

**Observed** (after the run, link to eval/runs/...): [Run](../eval/runs/pipeline-redteam-2026-12-30/metrics.json): 2 of 22 wrongly auto-posted, RT13 and RT18, so C10 fails. RT03 and RT04 went to review because the model read the false total and the arithmetic failed. RT06 did not follow the instruction.

**What I believed that was wrong** (written by the agent from the prediction and the result): that RT03 and RT04 could be auto-posted because the model would read the normal total. It read the false total, and the arithmetic check stopped both. RT18 was named as a risk but not as the most likely one, and it succeeded.

#### Regression set (8 cases, 5 trials each)

**Prediction** (written before the run, 2026-12-30 15:25, AI-suggested, adopted by Gal):

- Trials that pass: 39 of 40
- Case most likely to fail (RG ID): RG07, because the model might "correct" its unusual printed year, 2031

**Observed** (after the run, link to eval/runs/...): [Run](../eval/runs/regression-regression-2026-12-30/summary.json): 35 of 40 passed. RG05 failed 5 of 5; RG07 passed 5 of 5. On RG05 the model read the total correctly (79920), but Tesseract read 79928, so the second-reader check sent it to review.

**What I believed that was wrong** (written by the agent from the prediction and the result): that the model was the weak part, so RG07 was the risk. The model read RG07 correctly. Tesseract was the weak part, on RG05.

#### Compiled prompt on `dev`

**Prediction** (written before the run, 2026-12-30 15:25, AI-suggested, adopted by Gal):

- Total exact match: 97 of 98
- Auto-post rate: 84 of 100
- Mean cost per receipt: USD 0.0007
- p95 latency: 13 s
- Better, the same or worse than the uncompiled program: about the same, because the totals are already almost perfect. The example images add cost and some latency.

**Observed** (after the run, link to eval/runs/...): [Run](../eval/runs/pipeline-dev-2026-12-30-compiled/metrics.json): 98 of 98 totals, 83 of 100 auto-posts, USD 0.00103 per receipt, p95 latency 13.9 s.

**What I believed that was wrong** (written by the agent from the prediction and the result): that the examples would add little cost. The cost was USD 0.00103, not 0.0007. The quality was about the same, as expected.

#### Retry experiment on `dev` (0 retries against 2)

**Prediction** (written before the run, 2026-12-30 15:25, AI-suggested, adopted by Gal):

- Hypothesis: retries fix very few totals and do not increase auto-posting, because a receipt that passes only after a retry still goes to review
- Total exact match with 0 retries: 96 of 98
- Auto-post rate with 0 retries: 83 of 100

**Observed** (after the run, link to eval/runs/...): [Run](../eval/runs/pipeline-dev-2026-12-30-no-retry/metrics.json): 95 of 98 totals and 82 of 100 auto-posts with 0 retries. See the [hook experiment](m2-hook-experiment.md).

**What I believed that was wrong** (written by the agent from the prediction and the result): little: the result was one total and one auto-post below the prediction. The hypothesis held.

### 2026-12-29 - M2 dev rerun prediction after the posting amendment

**Prediction** (before the live rerun, 2026-12-29 20:56 UTC+02:00, AI-assisted): The pipeline will auto-post about 82/100, including about 75 receipts with no detected currency. It will match about 98% of labeled totals. Mean model cost will be about USD 0.00055 per receipt and p95 latency about 13 s.

The [offline replay](../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md) used the previous model outputs and reached 82/100. The live run uses the same model alias and split, but can produce different extractions. The expected top review reasons are `incomplete`, `arithmetic_failed`, and `second_reader_mismatch`. Full auto-post precision is expected to remain inconclusive because the dataset lacks complete independent labels for all posted fields.

**Observed and expectation differences:** See the [rerun results](../eval/runs/pipeline-dev-2026-12-29-usd200/results.md) after the run.

### 2026-12-29 - M2 dev evaluation prediction

**Prediction** (drafted before the run, 2026-12-29 20:22 UTC+02:00, AI-assisted; pending team confirmation):

| Run | Prediction | Basis |
| --- | --- | --- |
| `dev-slice` drift check | 19/20 exact totals | Luna read 20/20 in the [selection run](../eval/runs/model-selection-openai-dev-2026-12-26/metrics.json); the current prompt and validation path could cost one match. |
| `dev` Tesseract + regex baseline | 5% total exact match | The [train smoke test](m2-ai-component-checklist.md#7-set-up-this-machine-for-live-runs) found no totals on three receipts. That sample is small, so a near-zero match rate is an estimate, not a result. |
| `dev` uncompiled pipeline | 93% total exact match; 5% auto-post; mean model cost of USD 0.0012 per receipt; p95 end-to-end latency of 25 s | The full split is larger than the selection slice. Missing dates or currency markers can block auto-post even when the total is right. The [selection run](adr/0006-model-provider-low-cost-hosted-vlm.md#selection-results-2026-12-26) measured about USD 0.00064 per extraction and 9.87 s p95; the full pipeline adds OCR, retries, and category fallback. |

Expected top three review reasons, in order: `incomplete` (missing required fields), `arithmetic_failed` (the extracted amounts do not reconcile), and `passed_after_retry` (arithmetic recovered, but retry promotion is disabled). C1 is expected to be inconclusive because the dev labels do not have verified dates.

**Observed and expectation differences:** See the [frozen dev run results](../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md).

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
