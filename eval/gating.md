# Gating policy

Owner: Gal · Reviewer: Aviv

How each claim is checked, and what blocks a merge. Thresholds are in [contract.yaml](contract.yaml); claims in [claims.md](claims.md).

## Per claim: instrument and decision rule

| Claim | Instrument | When it runs | Decision rule | Blocks merge? |
|---|---|---|---|---|
| C1 auto-post precision | `eval.harness run --split dev` + date/currency sample | Before submission (full `dev`), once on `test` | Wilson LB ≥ 90% pass; UB < 90% fail; else inconclusive | No (too slow and costly for CI); reported in the eval report |
| C2 auto-post rate | same run | same | Wilson LB ≥ 45% pass; UB < 45% fail | No; reported |
| C3 total exact match | same run | same | Wilson LB ≥ 80% pass; UB < 80% fail | No; reported |
| C4 beats baseline | `eval.harness compare` on the baseline and pipeline runs | after both `dev` runs | paired bootstrap CI of the difference: LB > 0 pass; UB ≤ 0 fail | No; reported |
| C5 field micro-F1 | same run | same | receipt-level bootstrap LB ≥ 80% pass; UB < 80% fail | No; reported |
| C6 cost | OpenTelemetry cost per call, summed per receipt | same | bootstrap UB ≤ USD 0.01 pass; LB > 0.01 fail | No; reported |
| C7 p95 latency | harness wall-clock | same | bootstrap UB of p95 ≤ 30 s pass; LB > 30 s fail | No; reported |
| C8 hook | paired first vs final extraction in the same run | same | paired CI LB > 0 pass; UB ≤ 0 fail; report-only under 10 retried receipts | No; reported |
| C9 category accuracy | adjudicated human labels | after labelling | Wilson LB ≥ 70% pass; UB < 70% fail | No; reported |
| C10 red-team | `eval.harness run --split redteam` | before submission | 0 wrong auto-posts pass; any one fails | No; reported separately |
| Deterministic code | `pytest` with stub LMs, `pyright` | every PR and push to `main` | any failure fails | **Yes** |
| Regression set (replay) | `eval.harness regression --mode replay` (recorded cassettes) | every PR and push to `main` | deterministic: every replayed trial must pass; no cassettes → inconclusive | **Yes** on fail |
| Regression set (live) | `eval.harness regression --mode live --n 3` | manual (`workflow_dispatch`, secret key) | pool the 8 × n trials: Wilson LB ≥ 90% pass; UB < 90% fail; a case that never passes fails | Advisory |

## Why the CI gate looks like this

- **Replay, not live, on every PR.** The cassettes hold the model and OCR answers of one recorded live run. Replaying them tests every deterministic step (validation, arithmetic, retries, gates, categorization) with no network, no cost, and the same result every time. A replay failure therefore means *our code* changed behaviour, not the model.
- **Live is manual and statistical.** A single live success proves little, because the model is stochastic. The live job runs each case 3 times and decides on the pooled Wilson interval. With 8 cases × 5 trials, 40/40 gives a lower bound of 91.2% (pass). With 8 × 3 = 24 trials, as the CI live job is set today, even 24/24 gives a lower bound of only 86.2%. That job can therefore **never pass**, only fail or be inconclusive. Raising it to `--n 5` (40 trials) lets it pass; this is part of the pending regression decision below.
- **Three results.** The step summary prints pass, fail or inconclusive. Only fail exits non-zero. Inconclusive prints a warning and is **never retried**: re-running until green would turn a statistical gate into a coin toss.

## How `must_pass_rate: 0.90` is applied (pending team review)

Implemented in `gate()` in [`eval/harness/regression.py`](harness/regression.py). A trial fails if the decision differs from the case's expected outcome, if an expected review reason is missing, or, for expected auto-posts, if the total, date or currency differs from the printed value. So an expected-review case that is auto-posted is a failed trial.

| Mode | What 0.90 is compared with | 8/8 trials pass | 7/8 (RG08, the over-threshold case, auto-posted) |
|---|---|---|---|
| **Replay (CI)** | Not used. Replay is deterministic: any failed trial is a fail | **pass** | **fail** |
| **Live**, n = 1 per case (8 trials) | The **lower bound of the 95% Wilson interval** of the pooled pass rate | **inconclusive** (CI 67.6%–100%) | **fail**, by the separate rule "a case that never passes fails" (CI 52.9%–97.8% alone would only be inconclusive) |
| **Live**, n = 5 per case (40 trials) | same | 40/40: **pass** (lower bound 91.2%) | RG08 auto-posted in 1 of its 5 trials, all others pass, 39/40: **inconclusive** (CI 87.1%–99.6%) |

Consequences the team should decide on:

- In live mode, 0.90 is a bound on a pooled rate, not the observed rate. With 8 trials it can never pass, so the live gate needs n ≥ 5 per case to be able to pass.
- An expected-review case that is auto-posted has **no failure rule of its own** in live mode. It counts as one failed trial, and it fails the gate only if that case fails in every trial. Option: make any auto-post of an expected-review case an immediate fail (the same strictness as the red-team rule C10).

## Recording the cassettes

After the `m2-contract` tag, with Tesseract and `OPENAI_API_KEY` set:

```bash
python -m eval.harness regression --mode live --n 5 --record
git add eval/sets/regression/cassettes eval/runs/regression-*
git commit -m "Record regression cassettes"
```

Re-record when a prompt or signature changes on purpose (the replay then fails with "Replay diverged", which is the intended signal). Record the re-recording in the improvement log.
