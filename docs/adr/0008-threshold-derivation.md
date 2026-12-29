# ADR-0008: Derive the M2 thresholds from sample size, M1 targets and the baseline

- **Status:** Numbers approved by the team on 2026-12-29. Accepted when `eval/contract.yaml` is tagged `m2-contract`.
- **Date:** 2026-12-29
- **Milestone:** M2

## Context

M1 set draft targets in [design decision 9](../../openspec/changes/m1-receipt-ledger-requirements/design.md) and [verifiability.md §6](../verifiability.md#6-project-hook-arithmetic-guided-retry): auto-post precision ≥ 98%, auto-post rate ≥ 60%, total exact match ≥ 90%, field F1 ≥ 85%, mean cost ≤ USD 0.01 per receipt, p95 latency ≤ 30 s.

Milestone 2 requires each **Must** to be stated as a confidence bound and decided by a three-way rule (pass / fail / inconclusive). Our `dev` split has 100 receipts ([datasheet](../../eval/datasheet.md)). On 100 receipts, even 100/100 correct auto-posts give a Wilson lower bound of 96.3%, so a 98% Must on precision can never pass.

## Decision

Each quality threshold has three levels:

- **Must** is checked against the 95% CI bound and decides acceptance. It is set at a value that 100 receipts can actually show.
- **Plan** keeps the M1 target and is reported against the point estimate.
- **Wish** is a stretch value.

| Threshold | Must | Plan | Source of the Must |
|---|---|---|---|
| Auto-post precision | LB ≥ 90% | 98% | Sample size: ~60 auto-posts, so ≤ 1 error passes |
| Auto-post rate | LB ≥ 45% | 60% | Downstream cost: below half auto-posted, the product saves little |
| Total exact match | LB ≥ 80% | 90% | Baseline: selection run 20/20, Donut 10/20 fully correct |
| Field micro-F1 | LB ≥ 80% | 85% | Baseline: Donut 86.75% on dev-slice |
| Cost per receipt | UB ≤ USD 0.01 | USD 0.003 | M1 capacity/budget ceiling |
| p95 latency | UB ≤ 30 s | 20 s | M1 ceiling |

The full contract, with the alternative value considered next to each number, is in [eval/contract.yaml](../../eval/contract.yaml). The claims and their failure conditions are in [eval/claims.md](../../eval/claims.md).

The agent offered three options for the precision problem: keep 98% and accept "inconclusive", lower the Must, or leave every number blank for the team. The team chose to lower the Must and keep 98% as Plan.

## Alternatives considered

| Option | Why not chosen | When it would win |
|---|---|---|
| **Considered by the team:** keep the M1 auto-post precision target of 98% as the Must | With the 100-receipt `dev` split, even 100 correct auto-posts out of 100 give a 95% Wilson lower bound of about 96.3%, so a 98% Must could never pass. The team kept 98% as Plan and used the lower Must recorded in [contract.yaml](../../eval/contract.yaml) (0.90). | With a sufficiently large, representative sample of independently verified auto-posts. If every one is correct, at least 189 are needed for the lower bound to reach 98% |
| Use point estimates instead of bounds | Rule-breaking for M2. A 20-receipt point estimate of 100% says little. | Never for acceptance; fine for Plan/Wish reporting |
| Leave all numbers to measurement after the first run | Violates rule 1: the thresholds would be fitted to the results | Never |

## Consequences

- The precision claim (C1) can pass in M2, but only as "at least 90%". The M1 98% target stays unproven, and the report says so.
- The rate Must (45%) is low enough that a cautious gate design still passes. If the rate falls below Plan (60%), the report discusses it even though the Must passes.
- Slice floors are point estimates, because the slices are small (13–67 receipts).

## Revisit when

- A larger labelled cohort exists: raise the precision Must toward 98%.
- The human κ on category labels is lower than the category Must allows: amend C9 openly in `eval/contract-changes.md`.
- Measured cost is far below the ceiling (e.g. < USD 0.002): tighten the cost Must.
