# Milestone 2 reflection: Aviv

## 1. What I owned and reviewed

According to the [M2 ownership record](../m2-ownership.md), I owned:

- The [architecture decisions](../adr/), including the [threshold ADR](../adr/0008-threshold-derivation.md).
- The [receipt AI component](../../services/ai/), its [decomposition and failure behavior](../m2-decomposition.md), the [first versions](../m2-first-versions.md), [tests](../../services/ai/tests/), [telemetry](../../services/ai/vlm.py), and the [OCR baseline and its results](../../eval/runs/baseline-dev-2026-12-29/metrics.json).
- The [journal](../journal.md), [improvement log](../../improvement-log.md), and [ownership handover](../m2-ownership.md#handover-record).

I handed the [glossary](../glossary.md) over to Ido and stayed on as its reviewer. I also shared review responsibility for Gal's [evaluation work](../m2-eval-report.md) and Ido's [rubric and judge work](../../eval/judge/rubric.md). The [M2 index](../m2-index.md) lists the reviewers for individual artifacts.

## 2. Self-placement

These are the highest Bloom levels I can demonstrate without looking at the documents:

| Topic | Level | Evidence |
| --- | ---: | --- |
| AI component | 2 | I can explain why the model reads the receipt while deterministic checks decide whether to post it. For example, if format repair still leaves no valid extraction, the [pipeline routes the receipt to review](../m2-decomposition.md#degradation). |
| Prompt program | 3 | Ido and I wrote the [first DSPy signatures](../m2-first-versions.md#first-versions). I can show how to apply the revised extraction signature to a receipt that prints `85.000`: return a normalized amount without guessing the currency. |
| Evaluation | 4 | I can analyze the [replay of the frozen `dev` run](../../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md): the same model outputs made 7 receipts eligible after dropping date gating and 82 after the currency amendment. That measures the effect of the rules on eligibility, not the correctness of the resulting posts. |
| Judge and agreement | 2 | I can explain how the [category judge](../../eval/judge/calibration.md) could agree with people on 44 of 50 receipts and still fail calibration: it accepted 2 of 7 wrong pipeline categories, more than the allowed quarter. |

## 3. A decision I made: the amount gate

The [first full `dev` run](../../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md) auto-posted 0 of 100 receipts. Missing dates blocked all 100. After removing the date requirement in replay, missing currency was the main remaining blocker: 91 extractions had no currency. A bare amount is not a reliable measure of value: our evaluation rate was 18,473 IDR per USD.

I chose to replace the [IDR-only amount rule](../../eval/contract-changes.md) with a USD 200 cap. If either reader detects a currency, the pipeline checks the total in USD at the configured rate and sends totals above USD 200 to human review. If neither reader detects a currency, the amount check is skipped, but the other posting checks still apply.

My runner-up was to keep requiring a detected currency and send receipts without one to review. I would favor that rule if most ReceiptLens receipts had clear currency markings, because a missing currency would then be a useful warning that the reader missed something. I used AI to help diagnose the zero auto-posts; I made the policy decision myself.

## 4. An expectation I got wrong

I expected the model to read fewer totals correctly on the full `dev` set. The [December 29 pre-run prediction](../journal.md#2026-12-29---m2-dev-evaluation-prediction), which was AI-assisted, estimated 93% exact match. The [frozen run](../../eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md) got 97 of 98 labeled totals right (99.0%). That was better than I expected, even though nothing auto-posted.

I revised my view of where the problem was: on this split, the model could read the total correctly even when the posting rules sent a receipt to review. I changed the [amount and currency rule in the threshold contract](../../eval/contract-changes.md), not the extraction prompt. After both posting amendments, the [live rerun](../../eval/runs/pipeline-dev-2026-12-29-usd200/results.md) went from 0 to 83 auto-posts out of 100, while exact-total accuracy stayed at 97 of 98. More auto-posts did not prove that all posted fields were correct.

## 5. How I used and checked AI

I used AI to help implement the [receipt pipeline and its tests](../journal.md#2026-12-29--m2-pipeline-evaluation-harness-and-first-dev-runs), and to investigate why receipts went to review. We used [stub-model example tests](../../services/ai/tests/test_ai_signatures_v2.py) to check whether the code accepted valid typed outputs and rejected invalid ones. Those tests could check the contract, but not whether the model had read the image correctly.

For that, Gal and I [compared 12 amount mismatches with the original receipt images](../../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches). In our initial review, we found five model errors, five CORD label errors, and two cases where neither was wrong. On row 37, for example, the model included a gyro that CORD had omitted. The automated comparison against CORD counted 71 of 83 auto-posts as correct on the scored amounts; our initial image review raised that to 78 of 83. That was a check of the disputed amounts, not ground truth for every field on every receipt.

## 6. My M1 commitment

I did not change how I worked in M2 compared with M1.

## 7. My M3 commitment

**Predict before I run.** Before an evaluation run or an agent task, I will write down what I expect and why. For a receipt evaluation, I will record an expected exact-total count and auto-post count. Afterward, I will compare the result with my prediction and note what I got wrong without rewriting the original entry.
