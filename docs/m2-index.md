# M2 index (DRAFT)

Entry point for [Milestone 2](../Instructions/Milestone_2.md). Each document needs one owner and a different reviewer. The agent split the documents on 2026-12-30 at Gal's request, mostly by who worked on what. Everyone worked on most parts, so an owner is the person who explains the document. Gal reported on 2026-12-30 that the team had agreed on it.

| # | Document | State on 2026-12-30 | Owner | Reviewer |
| --- | --- | --- | --- | --- |
| 1 | [Specification](../openspec/changes/) | Draft: [evaluation change](../openspec/changes/m2-evaluation/proposal.md) added, with the unchanged M1 requirements | Ido | Gal |
| 2 | [Glossary](glossary.md) | M2 terms added | Ido | Aviv |
| 3 | [ADRs](adr/) | Provider (0006) and thresholds (0008) exist; OCR (0009) and retry (0012) decisions and judge (0010) decisions added; decomposition (0011) written from the recorded decisions; Aviv and Ido confirm 0010 and 0011 | Aviv | Gal |
| 4 | [Verifiability](verifiability.md) | Draft: claim mapping added; TEAM adds the course's rung names | Ido | Gal |
| 5 | [Component code](../services/ai/) | Done | Aviv | Gal |
| 6, 7 | [Decomposition and degradation](m2-decomposition.md) | Done | Aviv | Ido |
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
| 19 | [Gating policy](../eval/gating.md) and [CI](../.github/workflows/eval-gate.yml) | Live check raised to 5 trials per case; replay passes 40/40 after ADR-0009 | Gal | Aviv |
| 20 | [Regression set](../eval/sets/regression/) | 40/40 after ADR-0009; 35/40 before | Gal | Ido |
| 21 | [Red-team set](../eval/sets/redteam/README.md) | 0 of 22 wrongly auto-posted after ADR-0009; 2 before | Gal | Ido |
| 22 | [Runs](../eval/runs/) | Done; `test` scored once | Gal | Ido |
| 23 | [Rubric](../eval/judge/rubric.md) | v2 agreed; v1 in Git history | Ido | Aviv |
| 24 | [Human labels](../eval/judge/labels/) | All 100 labelled by Gal and Ido; decisions rechecked on 40 by Gal, agreed by Ido | Ido | Aviv |
| 25 | [Agreement report](../eval/judge/agreement.md) | Draft | Ido | Gal |
| 26 | Judge | [Built](../eval/judge/judge.py) and calibrated | Ido | Gal |
| 27 | [Calibration](../eval/judge/calibration.md) | Run once; the judge is not good enough | Ido | Aviv |
| 28 | [Evaluation report](m2-eval-report.md) | Draft | Gal | Aviv |
| 29 | [Journal](journal.md) | 29 and 30 December added; member minutes and chat exports missing | Aviv | Ido |
| 30 | [Improvement log](../improvement-log.md) | In progress | Aviv | Gal |
| 31 | [Hook experiment](m2-hook-experiment.md) | Done | Gal | Ido |
| 32 | [Session history](../history/) | Needs the later exports | everyone | |
| 33 | [Ownership and handover](m2-ownership.md) | Split agreed; handovers held, details of the talks missing | Aviv | Ido |
| 34 | Reflections, `docs/reflections/m2-<name>.md` | Missing | each student | |
