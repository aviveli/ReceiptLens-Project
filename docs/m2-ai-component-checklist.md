# Milestone 2 checklist: ReceiptLens AI component and evaluation suite

The AI reads receipt images and suggests an expense category when the Item Category Map has no match. Deterministic code validates the amounts and decides whether to auto-post or send the receipt to human review.

This checklist lists everything required before the M2 submission, in the order it must happen. Deliverable numbers (#) refer to [Milestone 2 requirements](../Instructions/Milestone_2.md) §3. Due: Wed 30 Dec, evening.

**Rules that apply throughout**

- Write a prediction entry in `docs/journal.md` **before** every eval run, spike and hook experiment (§4.6). Never edit a prediction after the run.
- Export every agent session verbatim to `history/`, named by date and member, and link it from the journal (#32).
- Record every failure of the component, the agent or the plan in `improvement-log.md`, with the measurement before and after (#30).
- Record each time the team overruled the agent: *"The agent proposed X; we chose Y because Z."*
- Never use gold labels or answer-bearing fields as input to the AI component.
- Pin the model to a dated snapshot ID. Record git SHA, dataset hash and sampling parameters in every run.

## Step 1: Build the AI component

### 1. Define the contracts

- [x] Define typed Pydantic models for receipts, line items, categories and decisions. Use exact decimals for amounts and distinguish missing values from zero.
- [x] Write the first DSPy prompt signatures as a team, without AI assistance.
- [x] Write the first retry and fallback policy without AI assistance.
- [x] Commit both first versions before AI critique. Link the commits, critique and accepted or rejected changes in `docs/m2-first-versions.md`.

### 2. Build the pipeline

- [x] Implement image extraction with a vision-language model. Validate every response and never guess unprinted fields.
- [x] Implement deterministic arithmetic checks for line items, subtotal, tax, service charge, discount and total.
- [x] Implement bounded arithmetic retries. Send the image and the exact mismatch, and preserve the original and revised extractions for comparison.
- [x] Run Tesseract OCR with regex independently to read the total and date.
- [x] Implement all five auto-post checks: arithmetic, completeness, date, amount and currency, and agreement with the second reader. Record every failed check and its reason.
- [x] Implement categorization. Check the Item Category Map first. Only if no item matches, send the item names and allowed categories to the text model.
- [x] Connect the steps into a pipeline. Keep model SDKs out of the deterministic domain code.

### 3. Test, measure and document

- [x] Trace every model call with OpenTelemetry. Record the model ID, token counts, cost, latency and retry index (#11).
- [x] Test every deterministic step and every degraded mode in `services/ai/tests/` with stubbed or replayed model responses. Never call a live model in unit tests (#10). Use the offline test cases below.
- [x] Make `pyright` clean. Confirm that the domain core imports no LLM SDK (#5).
- [x] Write [`docs/m2-decomposition.md`](m2-decomposition.md) (#6, #7):
  - [x] Diagram of the steps, each marked deterministic (D) or model-based (L).
  - [x] For every L step: signature, semantic postconditions (at least vocabulary membership and grounding) and failure policy.
  - [x] Why the split falls where it does: where the evidence or the verification changes.
  - [x] Degradation table: failure mode, trigger, record produced, downstream consequence. Retries must change something, and fallbacks honour the same contract.

## Step 2: Evaluation suite (before the first full `dev` run)

The contract must be committed and tagged **before** the first full `dev` run of the submitted program (Rule 1). Git history is the evidence.

- [ ] Write `eval/datasheet.md` from the datasheet template: source, sampling, time window, label provenance, version and hash, split sizes, missing labels, known leakage and the slices you report on, with reasons (#14).
- [ ] Build the human-verified date and currency sample. Inspect each image and record the printed value or `not_present`. CORD has no labels for these fields (see [dataset.md](dataset.md#scoring-policy-for-unlabelled-fields)).
- [ ] Write `eval/claims.md`. One row per claim with property, population, instrument, sample and aggregation, and a decision rule that can fail. State the sample size the rule needs and the difference it can detect (#15, §4.3).
- [ ] Write `eval/contract.yaml` for quality, cost per item and latency: scale, meter, Must (lower confidence bound), Plan, Wish, conditions, slice floors, non-regression and budget. Comment each number with its source and the alternative value considered (#16, §4.2). Require review by the evaluation owner in CODEOWNERS.
- [ ] Write the threshold-derivation ADR (#3).
- [ ] **Commit `eval/contract.yaml` and tag the commit `m2-contract`.**
- [ ] Create `eval/contract-changes.md`. Record every later change with date, old → new, reason and evidence, or write "none" (#17).
- [ ] Build the harness: one CLI command (for example `receiptlens eval --split dev`) that logs every input, output and assembled context and writes a run folder with metrics, CIs, slices, cost and latency (#18).
- [ ] Run the baseline through the same harness and metric. Record `dev` scores with CIs, cost and latency in `eval/runs/baseline-dev-<date>/`. Reproduce the published numbers or explain the gap (#12, #13).
- [ ] Build `eval/sets/regression/`: must-pass cases, separate from the representative sample, each with *n* runs and a pass count (#20).
- [ ] Build `eval/sets/redteam/`: at least 20 receipts with injected instructions or adversarial content. Record the property each one tests and score them separately from quality (#21).
- [ ] Write `eval/gating.md`: instrument and decision rule for each claim (#19).
- [ ] Add a CI job in `.github/workflows/` that runs the regression gate on a small slice with statistical acceptance and three results (pass, fail, inconclusive). Test deterministic code with replay cassettes. CI never retries until green (#19).

## Step 3: Team-labelled dimension and judge

The team-labelled dimension is **expense category** and the **auto-post vs. needs review** decision. Grading checks the order of these steps through the commit history (§4.4).

- [ ] Run the pipeline on about 20 `dev` receipts and draft `eval/judge/rubric.md`. Each criterion has a scale and anchored examples taken from real outputs (#23). Commit this first version.
- [ ] Two members each label the same 30 items **alone**: no AI help and no discussion. One file per labeller in `eval/judge/labels/`, with labeller and date (#24).
- [ ] Compute κ on the 30 items.
- [ ] Review the disagreements together. For each one, find the rubric clause that allowed both readings. Revise the rubric and commit the revised version (#23).
- [ ] Update `docs/glossary.md` with the terms the disagreements settled, linked to the disagreement (#2).
- [ ] Label the remaining items, up to at least 100 per labeller. Compute κ again.
- [ ] Write `eval/judge/agreement.md`: κ on the first 30, the disagreements and rubric clauses, the rubric changes and κ on the remaining items (#25).
- [ ] **Only then** write the judge program in `eval/judge/`. Use a judge model different from the generator, or explain in the ADR why that is acceptable (#26).
- [ ] Tune the judge on part of the labels. Measure it on the rest in `eval/judge/calibration.md`: agreement, κ, error rates per class, and which claims it is and is not good enough for (#27).
- [ ] Write the judge-design ADR (#3).

## Step 4: Optimize, run and experiment

- [ ] Optimize the DSPy program (BootstrapFewShot, MIPROv2 or GEPA). Save the compiled artifact in `artifacts/` with its optimization cost. Read the generated instructions and log any that contradict the spec in the improvement log (#9).
- [ ] Run the paired comparison of the compiled and uncompiled programs on the same `dev` receipts. Commit the runs to `eval/runs/` (#22).
- [ ] Run the full `dev` evaluation of the submission candidate. Commit every `dev` run that supports a reported number (#22).
- [ ] Categorize the first failures yourselves before any agent does. Start the failure taxonomy in the improvement log.
- [ ] Run the hook experiment on arithmetic-guided retry. Write the hypothesis and prediction first, then report the result with a confidence interval and what it changed, in `docs/m2-hook-experiment.md` (#31).
- [ ] Write the prediction, then run `test` **once** with the submitted program. Commit the run as it is, even if it fails a threshold. Never change a threshold after seeing `test` (Rule 2).

## Step 5: Report and update documents

- [ ] Write `docs/m2-eval-report.md` with all 11 sections of §4.5: system under test, results against the contract, baseline comparison, optimization, `dev` against `test`, predictions against observations, failure analysis, red-team results, judge, threats to validity and specification changes (#28).
- [ ] Update `openspec/` for the AI component and evaluation. Update or mark as unchanged on purpose every M1 requirement that M2 touches (#1).
- [ ] Write the remaining required ADRs, each with *Alternatives considered* and a switch condition (#3):
  - [x] Provider and model choice ([0006](adr/0006-model-provider-low-cost-hosted-vlm.md))
  - [ ] Decomposition of the AI component
  - [ ] Threshold derivation (Step 2)
  - [ ] Judge design (Step 3)
- [ ] Update `docs/verifiability.md`: each AI requirement mapped to its claim, rung on the verification ladder and eval artifact (#4).
- [ ] Update `docs/glossary.md` with degraded modes, rubric labels and failure categories (#2).
- [ ] Complete `docs/m2-first-versions.md` with the agent critique link and the accepted and rejected changes (#8).

## Step 6: Process records and submission

- [ ] Check `docs/journal.md`: one entry per session, including team sessions, and a prediction entry before every run (#29).
- [ ] Check `improvement-log.md` and `history/` are complete (#30, #32).
- [ ] Write `docs/m2-ownership.md`: owners in M1 and M2, the area that rotated, and the handover questions and answers (#33).
- [ ] Each student writes `docs/reflections/m2-<name>.md` with all seven parts of §4.7, each claim linked to a commit, journal entry, run or improvement-log entry (#34).
- [ ] Write `docs/m2-index.md` linking every document, with one owner and a different reviewer for each.
- [ ] Go through the submission checklist in [Milestone_2.md §7](../Instructions/Milestone_2.md#7-submission-checklist).
- [ ] Push and tag the submitted commit `m2`.

## Example: why arithmetic alone is not enough

Suppose a receipt shows a latte for 30,000 IDR, a sandwich for 50,000 IDR, tax of 8,000 IDR and a total of 88,000 IDR. The model reads the total as 85,000 IDR.

| Extraction | Arithmetic | Interpretation |
| --- | --- | --- |
| First attempt | 80,000 + 8,000 != 85,000 | The mismatch triggers a retry. |
| Retry corrects the total | 80,000 + 8,000 = 88,000 | Genuine repair: the amounts match the image. |
| Retry changes the tax | 80,000 + 5,000 = 85,000 | False repair: the numbers add up but the receipt is still wrong. |

Compare retry results against independently verified values, not just the arithmetic check.

## Offline test cases

| Scenario | Expected behavior under the M1 specification |
| --- | --- |
| All five checks pass on the first extraction | Auto-post. |
| A required field is missing | Route to review with `incomplete`. |
| The model response fails schema validation | Route to review with `validation_failed`. |
| Arithmetic still fails after the retry limit | Route to review with `arithmetic_failed`. |
| Arithmetic passes only after a retry | Route to review until retry promotion is enabled. |
| Model calls time out repeatedly | Route to review with `extraction_failed` after the attempt limit. |
| Tesseract disagrees on the total or date | Route to review with `second_reader_mismatch`. |
| Tesseract finds neither field | Mark the check not applicable. Do not block posting. |
| At least one item matches the map | Choose by matched spend without calling the category model. |
| No item matches the map | Call the text model and flag the category for confirmation. |
| Category call fails or returns an invalid category | Use `UNCATEGORIZED` without blocking posting. |
| The same inputs and settings are evaluated twice | Return identical decisions and reasons. |

## References

- [Milestone 2 requirements](../Instructions/Milestone_2.md)
- [ReceiptLens design](../openspec/changes/m1-receipt-ledger-requirements/design.md)
- [Arithmetic retry experiment](verifiability.md#6-project-hook-arithmetic-guided-retry)
