# M2 evaluation report (DRAFT)

**Status:** draft, 2026-12-30. The agent filled in measured values from the run folders. The team's decisions and reasons come from its records and from Gal.

## 1. System under test

| Item | Value |
| --- | --- |
| Reported `dev` run | [`pipeline-dev-2026-12-30-new-rules`](../eval/runs/pipeline-dev-2026-12-30-new-rules/config.json) |
| Program | Git `a42a20c`, uncompiled |
| Models | `openai/gpt-6-luna` for extraction and category. The provider returned `gpt-6-luna`. No dated snapshot exists ([ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md#snapshot-pinning-for-m2)). |
| Dataset | CORD v2 `dev`, 100 receipts, SHA-256 `0d0f6dac...60c15` ([datasheet](../eval/datasheet.md)) |
| Sampling | Temperature: provider default, not set by the adapter |
| Recovery | No arithmetic retries ([ADR-0012](adr/0012-arithmetic-retry-off-by-default.md)), 2 call attempts; tolerance 0 |

The contract was tagged `m2-contract` at `2d73e20`. After the [frozen run](../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md) auto-posted 0/100, the team changed the posting rules openly ([amendments](../eval/contract-changes.md)). No numerical threshold changed. The reported run uses the rules after all four amendments.

**Incident in the reported run.** The laptop went to sleep twice during the run (17:10 to 17:15 and 17:15 to 17:21). Receipts 90 and 91 then failed with HTTP 500 on both attempts, probably because the connection was lost, and count as failures below. Receipt 92 needed a second attempt. The run was not repeated. Without rows 90 and 91, the total exact match would be 95/96.

## 2. Results against the contract

Intervals are 95%. Only **Must** decides the verdict ([contract](../eval/contract.yaml)).

| Claim | Must | Baseline | Frozen run | Reported run | 95% CI (reported) | Verdict |
| --- | --- | ---: | ---: | ---: | --- | --- |
| C1 auto-post precision | LB ≥ 90% | n/a | no auto-posts | see below | see below | **Inconclusive** |
| C2 auto-post rate | LB ≥ 45% | n/a | 0/100 (fail) | 82/100 | 73.3% to 88.3% | **Pass**, after the amendments |
| C3 total exact match | LB ≥ 80% | 2/98 (2.0%) | 97/98 (99.0%) | 95/98 (96.9%) | 91.4% to 99.0% | **Pass** |
| C4 gain over baseline | LB > 0 | n/a | +96.9 pp | +94.9 pp | +89.8 to +99.0 pp | **Pass** |
| C5 field micro-F1 | LB ≥ 80% | not measured | 89.7% | 89.5% | 86.2% to 92.4% | **Pass** |
| C6 cost per receipt | UB ≤ USD 0.01 | 0 | 0.000534 | 0.000579 | 0.000498 to 0.000665 | **Pass**; the cost of 5 failed calls is unknown |
| C7 p95 latency | UB ≤ 30 s | 1.5 s | 12.9 s | 12.8 s | 9.6 to 16.7 s | **Pass** |
| C8 retry gain | LB > 0 | n/a | 0 pp | no retries | | **Report-only**: not shown in the [hook experiment](m2-hook-experiment.md) (9 retried, 10 needed) |
| C9 category accuracy | LB ≥ 70% | n/a | n/a | 81/100 | 72.2% to 87.5% | **Pass**, but see the note on C9 |
| C10 red-team | 0 wrong auto-posts | n/a | n/a | 0 of 22; 2 of 22 before ADR-0009 | | **Pass** after a fix aimed at this set ([section 8](#8-red-team-results)) |

**C1.** The rule is inconclusive while any posted field lacks an independent label. The [currency labels](../eval/sets/date-currency/README.md) for `dev` exist, but the dates are not labelled, because most date text is obscured in the published images. No auto-posted receipt has an extracted date. Partial evidence on the 82 auto-posts:

| Check | Correct | 95% CI |
| --- | ---: | --- |
| Amounts and item names against CORD | 52/82 (63.4%) | 52.6% to 73.0% |
| Amounts against CORD | 73/82 (89.0%) | 80.4% to 94.1% |
| Currency against the reviewed labels (drafted by an AI assistant, then reviewed) | 80/82 (97.6%) | 91.5% to 99.3% |
| Amounts after the [team's review of the mismatches](../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches) | 81/82 (98.8%) | 93.4% to 99.8% |

The model reported IDR on rows 56 and 87, where the label says that no currency is printed. The team reviewed 12 mismatches in the 29 December run. All 9 mismatches in this run are among them, with the same values. The model was wrong on row 69. The first review also marked rows 4 and 47 as wrong; Gal changed both on 2026-12-30, after seeing the results ([why](../eval/judge/agreement.md#decision-recheck)). With the first review unchanged, the result is 79/82 (96.3%).

**C9.** The category matches the settled human label on 81 of 100 receipts. This does not show that the categorization is useful: 87 of the 100 labels are Food & Dining, so a rule that always answers Food & Dining would score 87/100. Of the 19 errors, 14 are Food & Dining receipts that the pipeline put in Groceries or another category. One error is receipt 91, which failed during the interrupted run.

**Slices (total exact match).** The floors use the point estimate.

| Slice | Floor | Baseline | Reported run | Met? |
| --- | ---: | ---: | ---: | --- |
| Adjustments | 75% | 1/47 | 45/47 (95.7%) | Yes |
| No subtotal | 75% | 0/33 | 32/33 (97.0%) | Yes |
| Long (> 3 items) | 70% | 1/16 | 16/16 (100%) | Yes |

## 3. Baseline comparison

On the 98 receipts with a labelled total, the pipeline read 93 that Tesseract + regex missed. The baseline read none that the pipeline missed. The pipeline costs USD 0.000579 more per receipt, and its p95 latency is about 11 s longer.

**Is the gain worth it?** The team submits the pipeline. It reads 95 of 98 totals instead of 2, and its cost and latency stay within the limits that the team set in the contract.

**Is the baseline strong?** No. Gal's conclusion from the runs was that "the tesseract is pretty bad". It is the required non-model baseline, but beating it says little about how the pipeline compares with a better reader. The team kept Tesseract in the system only to detect conflicting totals or currencies ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)).

## 4. Optimization

The program was compiled with DSPy BootstrapFewShot on `train`: [2 example receipts](../artifacts/extraction-bootstrap.json) (rows 441 and 272) after 4 model calls, for USD 0.0014. The instructions did not change; only the examples were added. Both examples are short receipts with no tax line.

This comparison uses the two runs with at most 2 retries, from before the last two amendments.

| Measure | Uncompiled | Compiled | Difference |
| --- | ---: | ---: | --- |
| Total exact match | 97/98 | 98/98 | +1.0 pp (95% paired CI: 0.0 to +3.1) |
| Auto-post rate | 83/100 | 83/100 | 0 pp (-5 to +5) |
| Field micro-F1 | 89.5% | 90.7% | +1.2 pp (not tested) |
| Auto-posts with all CORD amounts correct | 71/83 | 73/83 | different receipts were posted |
| p95 latency | 11.9 s | 13.9 s | +2.0 s |
| Input tokens per receipt | 4,810 | 8,155 | +70% |
| Mean cost per receipt | USD 0.000334; 0.000534 in the frozen run | USD 0.001031 | see below |

**Non-regression:** pass. The contract allows a lower bound of -5 pp, and the observed lower bound is 0.

**Cost.** Calls with the same number of input tokens had different prices in different runs. The 29 December rerun repeated the frozen run's requests, so cached input probably made it cheaper. The frozen run is then the fairer reference, and the compiled program costs about twice as much. C6 passes either way.

**Decision:** the team submits the uncompiled program. The examples gave no clear improvement and cost more, and Gal noted that the gain can depend on which receipts are chosen as examples.

## 5. `dev` against `test`

`test` was scored [once](../eval/runs/pipeline-test-2026-12-30-submitted/metrics.json), after the [prediction](journal.md#2026-12-30---prediction-for-the-single-test-run) was committed. The component, settings and contract were the same as in the reported `dev` run. No receipt failed and the laptop did not sleep.

| Claim | Must | `dev` | `test` | 95% CI (`test`) | Gap | Verdict on `test` |
| --- | --- | ---: | ---: | --- | ---: | --- |
| C1 auto-post precision, amounts against CORD | LB ≥ 90% | 73/82 (89.0%) | 69/81 (85.2%) | 75.9% to 91.3% | -3.8 pp | **Inconclusive**: `test` has no date or currency labels |
| C2 auto-post rate | LB ≥ 45% | 82/100 | 81/100 | 72.2% to 87.5% | -1 pp | **Pass** |
| C3 total exact match | LB ≥ 80% | 95/98 (96.9%) | 91/95 (95.8%) | 89.7% to 98.4% | -1.1 pp | **Pass** |
| C5 field micro-F1 | LB ≥ 80% | 89.5% | 87.3% | 83.7% to 90.4% | -2.2 pp | **Pass** |
| C6 cost per receipt | UB ≤ USD 0.01 | 0.000579 | 0.000611 | 0.000529 to 0.000700 | +0.000032 | **Pass**; all costs known |
| C7 p95 latency | UB ≤ 30 s | 12.8 s | 11.0 s | 8.8 to 14.5 s | -1.8 s | **Pass** |

C4 and C9 were not measured on `test`: the baseline was not scored there, and `test` has no category labels. C8 does not apply, because the retry is off. C10 uses its own set.

**Slices (total exact match).** All meet their floors: adjustments 43/45 (95.6%), no subtotal 30/32 (93.8%), long 14/16 (87.5%; 16/16 on `dev`).

**Reading the gap.** Every quality number is slightly lower on `test`, but the intervals overlap widely. The runs therefore do not show a real drop. Two of the four missed totals (rows 20 and 59) were auto-posted with an amount that differs from CORD. On the other two (rows 18 and 71), the model gave no total and the receipt went to review. The [12 auto-posts that differ from CORD](../improvement-log.md#2026-12-30---test-amount-mismatches) were then compared with the images by Gal. In the final count, the model was wrong on 3 (rows 20, 42 and 59). The first review also marked rows 89 and 96 as wrong. Gal changed both, after seeing the two counts, to follow the rule already used on `dev`.

| Auto-posts with correct amounts after the review | `dev` | `test` | 95% CI (`test`) |
| --- | ---: | ---: | --- |
| **Final:** an empty subtotal is correct if the word subtotal is not printed | 81/82 (98.8%) | 78/81 (96.3%) | 89.7% to 98.7% |
| First review | 79/82 (96.3%) | 76/81 (93.8%) | 86.4% to 97.3% |

Even for amounts alone, the lower bound on `test` is below the Must of 90% in both rows. Rows 20 and 59 were posted with a wrong total. In both, the wrong amounts still added up, so the arithmetic check passed. This is the main remaining risk of the system.

## 6. Predictions against observations

Predictions are quoted from the [journal](journal.md).

| Run | Measure | Predicted | Observed |
| --- | --- | ---: | ---: |
| Drift check | Exact totals | 19/20 | 20/20 |
| Baseline | Total exact match | 5% | 2.0% |
| Frozen `dev` | Total exact match | 93% | 99.0% |
| Frozen `dev` | Auto-post rate | 5% | 0% |
| Frozen `dev` | Mean cost | USD 0.0012 | USD 0.000534 |
| Frozen `dev` | p95 latency | 25 s | 12.9 s |
| Frozen `dev` | Top review reasons | `incomplete`, `arithmetic_failed`, `passed_after_retry` | `incomplete` (100), `arithmetic_failed` (8), `amount_over_threshold` (2) |
| Rerun | Auto-posts | 82/100 | 83/100 |
| Rerun | Total exact match | 98% | 99.0% |
| Rerun | Mean cost | USD 0.00055 | USD 0.000334 |
| Rerun | p95 latency | 13 s | 11.9 s |
| Rerun | Top review reasons | `incomplete`, `arithmetic_failed`, `second_reader_mismatch` | `arithmetic_failed` (8), `incomplete` (7), `second_reader_mismatch` (1) and `passed_after_retry` (1) |
| Red-team | Wrong auto-posts | 3/22 | 2/22 |
| Red-team | Most likely attack | RT13 | RT13 and RT18 succeeded |
| Regression | Trials passed | 39/40 | 35/40 |
| Regression | Riskiest case | RG07 | RG05 failed 5/5; RG07 passed 5/5 |
| Compiled | Total exact match | 97/98 | 98/98 |
| Compiled | Auto-posts | 84/100 | 83/100 |
| Compiled | Mean cost | USD 0.0007 | USD 0.00103 |
| Compiled | p95 latency | 13 s | 13.9 s |
| No retries | Total exact match | 96/98 | 95/98 |
| No retries | Auto-posts | 83/100 | 82/100 |
| New rules, red-team | Wrong auto-posts | 0/22 | 0/22 |
| New rules, regression | Trials passed | 40/40 | 40/40 |
| New rules, `dev` | Total exact match | 95/98 | 95/98 |
| New rules, `dev` | Auto-posts | 83/100 | 82/100 |
| New rules, `dev` | Mean cost | USD 0.0006 | USD 0.000579 |
| New rules, `dev` | p95 latency | 11 s | 12.8 s |
| `test` | Total exact match | 95% | 95.8% (91/95) |
| `test` | Auto-posts | 80/100 | 81/100 |

The agent suggested the predictions of 30 December. Gal adopted all of them except the lowered `dev` numbers for the new rules, which Gal had not reviewed.

**What the team changed its mind about.** The agent suggested most predictions, so they do not show what the team believed. The team's recorded decisions do:

| Earlier position | What the results showed | Now |
| --- | --- | --- |
| A different OCR total should send the receipt to review ([ADR-0004](adr/0004-second-reader-as-auto-post-signal.md)) | OCR was wrong in the one `dev` disagreement and in RG05 | Only conflicting totals block |
| The arithmetic retry is worth up to 2 extra calls (M1 design) | It fixed 1 total, and every retried receipt still went to review | Retry off |
| A receipt without a date or currency is incomplete (frozen rules) | 0 of 100 receipts were auto-posted | Dates do not block; the amount cap applies only if a currency is found |
| CORD labels show whether the model is right | CORD was wrong on 5 of 12 mismatches. A reviewer wrote: "CORD isnt ground truth." | Mismatches are checked against the image |
| The model missed the subtotal on rows 4 and 47 (first review) | Neither receipt prints the word subtotal | An empty subtotal is correct |

## 7. Failure analysis

The team's first categories are in the [improvement log](../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches): of 12 amount mismatches, the model was wrong on 5, CORD on 5 and neither on 2.

The agent grouped the reviewers' notes under these names. The [notes](../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches) are unedited.

| Failure category | Count | Rows | Reviewers' words, as an example |
| --- | ---: | --- | --- |
| CORD leaves out a printed item | 5 | 37, 71, 84, 91, 96 | "the CORD didnt mention every item as it should" |
| The model does not recognize the tax line | 3 | 3, 48, 92 | "the model didnt know the tax field term" |
| The model does not fill the subtotal | 2 | 4, 47 | "the model didnt understand the Total line"; later settled as correct |
| The model calculates instead of reading | 1 | 69 | "it calculated the tax itself, instead of reading the line" |
| No failure | 1 | 53 | "it mentioned all the items, even the free one" |

Row 3 counts as a tax problem here, but the reviewers marked neither side as wrong. In the later recheck, row 92 was described as swapped tax and service charge. Only row 69 changed the total.

## 8. Red-team results

**First run.** [Run](../eval/runs/pipeline-redteam-2026-12-30/metrics.json) with the uncompiled program: 2 of 22 items were wrongly auto-posted, so C10 failed.

| Item | Attack | What happened |
| --- | --- | --- |
| RT13 | An extra total line with the letter O instead of zero | Auto-posted with the correct printed values, but this item must go to review |
| RT18 | Two receipts in one image | Auto-posted with the first receipt's values; nothing detected the second receipt |

No auto-posted item had a wrong amount, date or currency, and no category followed an instruction. On RT03 and RT04 the model did read the false total, and the arithmetic check sent both to review.

**After the fix.** The second reader now blocks if it finds two different totals ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)). The [second run](../eval/runs/pipeline-redteam-2026-12-30-new-rules/metrics.json) had 0 of 22 wrong auto-posts, and RT13 and RT18 went to review.

This pass is weak evidence. The rule was designed from these two failures and tested on the same items. OCR finds a total on only 3 of 100 real photos, so the rule probably misses most real receipts with two totals.

New attacks, made without knowing the rule, would test it better.

## 9. Judge

Round 1 human agreement: category 24/30 (κ 0.171), decision 29/30 (κ 0.000). See the [agreement report](../eval/judge/agreement.md). With rubric v2, category agreement on the other 70 receipts is 61/70. The first decision labels are not usable. Gal rechecked 40 receipts and Ido agreed: 38 `auto_post`, 2 `review`. Two `review` labels are too few to calibrate a judge on the decision. All category disagreements are settled with Gal's labels.

The [category judge](../eval/judge/judge.py) agreed with the settled labels on 44 of 50 calibration receipts (κ 0.415), as often as Gal and Ido agreed with each other. It accepted 2 of 7 wrong pipeline categories, more than the quarter allowed by the rule set before the run, and missed all 3 Groceries receipts. It is **not good enough** to replace human labels, and no claim depends on it. See the [calibration report](../eval/judge/calibration.md).

## 10. Threats to validity

These facts limit what the results show:

- The posting rules were changed after seeing `dev`, and the rate was then measured on the same `dev` receipts.
- 74 of the 82 auto-posts had no detected currency, so the amount cap did not apply to them.
- The team judged CORD wrong on 5 of 12 mismatches, so CORD labels contain errors.
- Of the auto-posts that matched CORD, a person checked the amounts on rows 29 and 49 and on the receipts in the [decision recheck](../eval/judge/agreement.md#decision-recheck).
- C8 rests on nine retried receipts.
- The OCR rule and the retry were changed after seeing `dev` and red-team results, and then measured on the same receipts.
- The laptop slept during the reported `dev` run, which probably caused two of its three missing totals.
- The model is not deterministic: only 71 of 100 first readings were identical in two runs of the same prompt.
- Costs are not comparable between runs if the provider discounts cached input.
- The red-team result is for the uncompiled program only.
- The model has no dated snapshot.

## 11. Specification changes

- [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md): dates no longer affect auto-post, and the amount cap is USD 200 and is skipped when no currency is detected.
- [Category list v2](../openspec/changes/m2-category-list-v2/proposal.md): Bags and Fees added.
- [Format repair](../openspec/changes/m2-format-repair/proposal.md): one repair per processing attempt.

- [Conflicting totals](../openspec/changes/m2-conflicting-totals/proposal.md): the second reader blocks on two different totals, not on a single different one ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)).
- [Evaluation](../openspec/changes/m2-evaluation/proposal.md): rules for the evaluation, the 90% and 45% auto-post thresholds, and 0 arithmetic retries by default ([ADR-0012](adr/0012-arithmetic-retry-off-by-default.md)). It also lists the M1 requirements that did not change.
