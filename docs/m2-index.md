# M2 index (DRAFT)

Entry point for [Milestone 2](../Instructions/Milestone_2.md). Each document needs one owner and a different reviewer. The agent split the documents on 2026-12-30 at Gal's request, mostly by who worked on what. Everyone worked on most parts, so an owner is the person who explains the document. **TEAM: Aviv and Ido confirm the split.**

| # | Document | State on 2026-12-30 | Owner | Reviewer |
| --- | --- | --- | --- | --- |
| 1 | [Specification](../openspec/changes/) | Needs an update for the evaluation | Ido | Gal |
| 2 | [Glossary](glossary.md) | Needs the M2 terms | Ido | Aviv |
| 3 | [ADRs](adr/) | Provider (0006) and thresholds (0008) exist; OCR (0009) and retry (0012) decisions added; judge (0010) and decomposition (0011) are missing | Aviv | Gal |
| 4 | [Verifiability](verifiability.md) | Needs the claim mapping | Ido | Gal |
| 5 | [Component code](../services/ai/) | Done | Aviv | Gal |
| 6, 7 | [Decomposition and degradation](m2-decomposition.md) | Needs the amended date and amount rules | Aviv | Ido |
| 8 | [First versions](m2-first-versions.md) | Done | Aviv | Gal |
| 9 | [Compiled program](../artifacts/extraction-bootstrap.json) | Done; the team submits the uncompiled program | Gal | Aviv |
| 10 | [Component tests](../services/ai/tests/) | Done | Aviv | Ido |
| 11 | [Telemetry](../services/ai/vlm.py) | Done | Aviv | Gal |
| 12 | [Baseline](../services/ai/ocr.py) | Done | Aviv | Ido |
| 13 | [Baseline results](../eval/runs/baseline-dev-2026-12-29/metrics.json) | Done | Aviv | Ido |
| 14 | [Datasheet](../eval/datasheet.md) | Approved | Gal | Aviv |
| 15 | [Claims](../eval/claims.md) | Approved | Gal | Aviv |
| 16 | [Threshold contract](../eval/contract.yaml) | Tagged `m2-contract` | Gal | Aviv |
| 17 | [Contract amendments](../eval/contract-changes.md) | Four entries | Gal | Aviv |
| 18 | [Harness](../eval/harness/) | Done | Gal | Ido |
| 19 | [Gating policy](../eval/gating.md) and [CI](../.github/workflows/eval-gate.yml) | Regression rule undecided; replay passes 40/40 after ADR-0009 | Gal | Aviv |
| 20 | [Regression set](../eval/sets/regression/) | Live run 35/40; repeat it with the new second-reader rule | Gal | Ido |
| 21 | [Red-team set](../eval/sets/redteam/README.md) | Run: 2 of 22 wrongly auto-posted; repeat it with the new second-reader rule | Gal | Ido |
| 22 | [Runs](../eval/runs/) | `test` missing | Gal | Ido |
| 23 | [Rubric](../eval/judge/rubric.md) | v2 agreed; v1 in Git history | Ido | Aviv |
| 24 | [Human labels](../eval/judge/labels/) | All 100 labelled by Gal and Ido; decisions rechecked on 40 by Gal, agreed by Ido | Ido | Aviv |
| 25 | [Agreement report](../eval/judge/agreement.md) | Draft | Ido | Gal |
| 26 | Judge | [Built](../eval/judge/judge.py); not calibrated | Ido | Gal |
| 27 | Calibration, `eval/judge/calibration.md` | Missing | Ido | Aviv |
| 28 | [Evaluation report](m2-eval-report.md) | Draft | Gal | Aviv |
| 29 | [Journal](journal.md) | Needs the 29 and 30 December sessions | Aviv | Ido |
| 30 | [Improvement log](../improvement-log.md) | In progress | Aviv | Gal |
| 31 | [Hook experiment](m2-hook-experiment.md) | Done; one `TEAM:` question open | Gal | Ido |
| 32 | [Session history](../history/) | Needs the later exports | everyone | |
| 33 | [Ownership and handover](m2-ownership.md) | Split done; handover record missing | Aviv | Ido |
| 34 | Reflections, `docs/reflections/m2-<name>.md` | Missing | each student | |
