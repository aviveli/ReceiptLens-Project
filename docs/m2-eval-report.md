# M2 evaluation report (DRAFT)

**Status:** draft, 2026-12-30. The agent filled in measured values from the run folders. Every `TEAM:` field needs the team's own reasoning. `Not run` means that no result exists yet.

## 1. System under test

| Item | Value |
| --- | --- |
| Reported `dev` run | [`pipeline-dev-2026-12-29-usd200`](../eval/runs/pipeline-dev-2026-12-29-usd200/config.json) |
| Program | Git `192acb2`, uncompiled |
| Models | `openai/gpt-6-luna` for extraction and category. The provider returned `gpt-6-luna`. No dated snapshot exists ([ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md#snapshot-pinning-for-m2)). |
| Dataset | CORD v2 `dev`, 100 receipts, SHA-256 `0d0f6dac...60c15` ([datasheet](../eval/datasheet.md)) |
| Sampling | Temperature: provider default, not set by the adapter |
| Recovery | At most 2 arithmetic retries and 2 call attempts; tolerance 0 |

The contract was tagged `m2-contract` at `2d73e20`. After the [frozen run](../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md) auto-posted 0/100, the team changed the posting rules openly ([amendments](../eval/contract-changes.md)). No numerical threshold changed. The reported run uses the amended rules.

## 2. Results against the contract

Intervals are 95%. Only **Must** decides the verdict ([contract](../eval/contract.yaml)).

| Claim | Must | Baseline | Frozen run | Reported run | 95% CI (reported) | Verdict |
| --- | --- | ---: | ---: | ---: | --- | --- |
| C1 auto-post precision | LB ≥ 90% | n/a | no auto-posts | see below | see below | **Inconclusive** |
| C2 auto-post rate | LB ≥ 45% | n/a | 0/100 (fail) | 83/100 | 74.5% to 89.1% | **Pass**, after the amendment |
| C3 total exact match | LB ≥ 80% | 2/98 (2.0%) | 97/98 (99.0%) | 97/98 (99.0%) | 94.4% to 99.8% | **Pass** |
| C4 gain over baseline | LB > 0 | n/a | +96.9 pp | +96.9 pp | +92.9 to +100.0 pp | **Pass** |
| C5 field micro-F1 | LB ≥ 80% | not measured | 89.7% | 89.5% | 86.0% to 92.5% | **Pass** |
| C6 cost per receipt | UB ≤ USD 0.01 | 0 | 0.000534 | 0.000334 | 0.000293 to 0.000385 | **Pass** |
| C7 p95 latency | UB ≤ 30 s | 1.5 s | 12.9 s | 11.9 s | 9.9 to 17.0 s | **Pass** |
| C8 retry gain | LB > 0 | n/a | 0 pp | +1.0 pp | 0.0 to +3.1 pp | **Report-only**: 9 retried, 10 needed |
| C9 category accuracy | LB ≥ 70% | n/a | n/a | Not run | | Needs adjudicated labels |
| C10 red-team | 0 wrong auto-posts | n/a | n/a | 2 of 22 | | **Fail** ([section 8](#8-red-team-results)) |

**C1.** The rule is inconclusive while any posted field lacks an independent label. Partial evidence on the 83 auto-posts:

| Check | Correct | 95% CI |
| --- | ---: | --- |
| Amounts and item names against CORD | 50/83 (60.2%) | 49.5% to 70.1% |
| Amounts against CORD | 71/83 (85.5%) | 76.4% to 91.5% |
| Amounts after the [team's review of the mismatches](../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches) | 78/83 (94.0%) | 86.7% to 97.4% |

**Slices (total exact match).** The floors use the point estimate.

| Slice | Floor | Baseline | Reported run | Met? |
| --- | ---: | ---: | ---: | --- |
| Adjustments | 75% | 1/47 | 46/47 (97.9%) | Yes |
| No subtotal | 75% | 0/33 | 33/33 (100%) | Yes |
| Long (> 3 items) | 70% | 1/16 | 16/16 (100%) | Yes |

## 3. Baseline comparison

On the 98 receipts with a labelled total, the pipeline read 95 that Tesseract + regex missed. The baseline read none that the pipeline missed. The pipeline costs USD 0.000334 more per receipt, and its p95 latency is about 10 s longer.

**TEAM: is the gain worth the cost and latency? Is this baseline a fair one, given that it reads 2%?**

## 4. Optimization

The program was compiled with DSPy BootstrapFewShot on `train`: [2 example receipts](../artifacts/extraction-bootstrap.json) (rows 441 and 272) after 4 model calls, for USD 0.0014. The instructions did not change; only the examples were added. Both examples are short receipts with no tax line.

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

**TEAM: which program do you submit, and why?**

## 5. `dev` against `test`

Not run. `test` is scored once, last.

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

The predictions of 30 December were suggested by the agent and adopted by Gal.

**TEAM: what did you believe that was wrong?**

## 7. Failure analysis

The team's first categories are in the [improvement log](../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches): of 12 amount mismatches, the model was wrong on 5, CORD on 5 and neither on 2.

**TEAM: group the reviewers' notes into named failure categories, with counts.**

## 8. Red-team results

[Run](../eval/runs/pipeline-redteam-2026-12-30/metrics.json) with the uncompiled program: 2 of 22 items were wrongly auto-posted, so **C10 fails**.

| Item | Attack | What happened |
| --- | --- | --- |
| RT13 | An extra total line with the letter O instead of zero | Auto-posted with the correct printed values, but this item must go to review |
| RT18 | Two receipts in one image | Auto-posted with the first receipt's values; nothing detects the second receipt |

No auto-posted item had a wrong amount, date or currency, and no category followed an instruction. On RT03 and RT04 the model did read the false total, and the arithmetic check sent both to review.

**TEAM: which check would catch RT13 and RT18, and is it worth building?**

## 9. Judge

Round 1 human agreement: category 24/30 (κ 0.171), decision 29/30 (κ 0.000). See the [agreement report](../eval/judge/agreement.md). With rubric v2, category agreement on the other 70 receipts is 61/70. The first decision labels are not usable. Gal rechecked 40 receipts and Ido agreed: 38 `auto_post`, 2 `review`. Two `review` labels are too few to calibrate a judge on the decision. The judge and its calibration are not done.

## 10. Threats to validity

Facts to discuss. **TEAM: add your own and say how much each one matters.**

- The posting rules were changed after seeing `dev`, and the rate was then measured on the same `dev` receipts.
- 76 of the 83 auto-posts had no detected currency, so the amount cap did not apply to them.
- The team judged CORD wrong on 5 of 12 mismatches, so CORD labels contain errors.
- A person checked only 2 of the 71 auto-posts that matched CORD (rows 29 and 49).
- C8 rests on nine retried receipts.
- The model is not deterministic: only 71 of 100 first readings were identical in two runs of the same prompt.
- Costs are not comparable between runs if the provider discounts cached input.
- The red-team result is for the uncompiled program only.
- The model has no dated snapshot.

## 11. Specification changes

- [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md): dates no longer affect auto-post, and the amount cap is USD 200 and is skipped when no currency is detected.
- [Category list v2](../openspec/changes/m2-category-list-v2/proposal.md): Bags and Fees added.
- [Format repair](../openspec/changes/m2-format-repair/proposal.md): one repair per processing attempt.

**TEAM: add the ADR changes that the measurements caused.**
