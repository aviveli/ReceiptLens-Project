# Milestone 2 tracker: ReceiptLens AI component and evaluation suite

The AI reads receipt images and suggests an expense category when the Item Category Map has no match. Deterministic code validates the amounts and decides whether to auto-post or send the receipt to human review.

This file is the team's single list of M2 tasks: what is done, what is left, and who does it. Deliverable numbers (#) refer to [Milestone 2 requirements](../Instructions/Milestone_2.md) §3. **Due: Wed 30 Dec, evening.**

## How to use this file

- **Status:** ✅ done · 🟡 drafted, needs team review · ⬜ to do · ⛔ blocked (the blocker is named).
- When you finish a task, change its status in the same commit as the work, and put your name in **Owner**.
- [Do next](#do-next) explains *what, where and how* for the open tasks, in the order they must happen. The [full tracker](#full-tracker) lists every task.
- Some steps are graded by the **order in git history**. Never reorder them: the contract tag comes before the first full `dev` run, the 30 blind labels come before the rubric is final, and the judge comes after κ.

## Status at a glance (2026-12-30)

| Step | ✅ | 🟡 | ⬜ |
|---|---:|---:|---:|
| 1. AI component | 15 | 0 | 0 |
| 2. Evaluation suite | 15 | 1 | 2 |
| 3. Labels, κ and judge | 6 | 4 | 0 |
| 4. Optimize, run, experiment | 4 | 2 | 1 |
| 5. Report and documents | 1 | 2 | 7 |
| 6. Process records and submission | 0 | 2 | 7 |

## Rules that apply throughout

- Write a **prediction entry** in `docs/journal.md` **before** every eval run, spike and hook experiment (§4.6). Never edit a prediction after the run. The template is in [Do next, task 8](#8-write-the-prediction-entry-before-the-first-run).
- Export every agent session verbatim with `/export` to `history/YYYY-MM-DD-<name>.md` and link it from the journal (#32).
- Record every failure of the component, the agent or the plan in `improvement-log.md`, with the measurement before and after (#30).
- Record each time the team overruled the agent: *"The agent proposed X; we chose Y because Z."*
- Never use gold labels or answer-bearing fields as input to the AI component.
- Commit before every reported run: the harness refuses to run with uncommitted changes in `services/` or `eval/harness/`.

---

## Do next

Tasks 1–9 must be done **before** the `m2-contract` tag (task 9). Tasks 10–14 come right after it.

### 1. ADR-0008 alternative ✅ — still open: decide the regression rule

- **Who:** the team (5 min). **Where:** [ADR-0008](adr/0008-threshold-derivation.md), table *Alternatives considered*.
- **Still open:** decide the regression rule. The verdicts for 8/8 and 7/8 are in [gating.md](../eval/gating.md#how-must_pass_rate-090-is-applied-pending-team-review). Decide whether 0.90 stays, and whether an auto-posted expected-review case should fail immediately.
- **Done 2026-12-29:** the alternative is recorded: keep 98% as Must, rejected because 100/100 gives only a 96.3% lower bound.
- **How:** replace the `TODO (team)` row with one alternative **you** discussed for a threshold (for example "auto-post rate Must 0.50 instead of 0.45"), why you rejected it, and when it would win. Write it in your own words: the interview checks that you can explain it.
- **Done ✅ 2026-12-29:** numbers approved by the team; owner Gal, reviewer Aviv; `.github/CODEOWNERS` points to `@lidar9000`. Still open: on GitHub, *Settings → Branches → main → Require review from Code Owners* (repo admin).

### 2. (done) CODEOWNERS and temperature

Decided 2026-12-29: CODEOWNERS created; temperature stays at the provider default, the same as the 2026-12-26 reference run (recorded in `contract.yaml`). Task 4 below is closed.

### 3. Send the snapshot question to the instructor

- **Who:** Aviv (or whoever emails the instructor). **Where:** the question is ready in [ADR-0006, Snapshot pinning](adr/0006-model-provider-low-cost-hosted-vlm.md#snapshot-pinning-for-m2).
- **How:** copy the quoted question into an email or forum post. When the answer arrives, write it and its date under *Status* in ADR-0006.
- **Until then:** the team pin (behaviour reference 2026-12-26 plus a drift check) is already in the contract. Nothing is blocked.

### 4. (done) Decide the sampling temperature

- **Who:** the AI-component owner. **Where:** `services/ai/vlm.py`, method `_request` (the `self._complete(...)` call), and `system_under_test.sampling` in `contract.yaml`.
- **Why:** rule 4 asks you to record the sampling parameters. Today the adapters send no temperature, so the provider default is used.
- **How:** choose one:
  - Add `temperature=0` to the `self._complete(...)` call. Results are more repeatable. Run `python -m pytest services/ai/tests` afterwards.
  - Keep the provider default and write the reason in the contract comment.
- **Done when:** the contract states the value, and the code matches it.

### 5. Seed the Item Category Map from `train` ✅ (2026-12-29)

- **Done:** 111 names mapped, 39 left blank. Bags and Fees became categories (list v2), and they never outweigh other items ([OpenSpec change `m2-category-list-v2`](../openspec/changes/m2-category-list-v2/proposal.md)). Still open from that change: glossary entries (task 1.5).


- **Who:** one member (≈ 30 min). **Where:** [`eval/config/item-category-map.csv`](../eval/config/item-category-map.csv) (150 most frequent item names in CORD train, already generated).
- **How:**
  1. Open the CSV in VS Code or Excel. Keep the columns `name,count,category`.
  2. In `category`, write exactly one of: `Food & Dining`, `Groceries`, `Transport`, `Shopping`, `Health`, `Entertainment`, `Bills & Utilities`, `Other`, `Bags`, `Fees` (v2 list, [OpenSpec change](../openspec/changes/m2-category-list-v2/proposal.md)). The spelling must be exact.
  3. Leave `category` empty when you are not sure. An empty row stays unmapped, and the LLM fallback decides.
  4. Do **not** add names from `dev` receipts: that would leak dev into the configuration.
  5. Commit: `git commit -m "Seed the Item Category Map from train (<name>)"`.
- **Done when:** the file is committed. The harness loads it automatically.

### 6. Label date and currency on the 100 dev receipts

- **Who:** one member, or two who then adjudicate (≈ 1–1.5 h). **Where:** [`eval/sets/date-currency/dev.csv`](../eval/sets/date-currency/dev.csv). The rules are in [its README](../eval/sets/date-currency/README.md).
- **How:**
  1. `python -m eval.harness export-images --split dev`. The images go to `data/images/`, which git ignores.
  2. For row `N`, open `data/images/dev-00N.jpg` (zero-padded, e.g. `dev-007.jpg`).
  3. `date`: the printed date as `YYYY-MM-DD`, or `not_present`. `currency`: `IDR` if `Rp`/`IDR` is printed, or `not_present`. Never guess.
  4. Write hard cases in the *Notes* table of the README.
- **Done when:** every row is filled and committed. Without it, the precision claim (C1) is "inconclusive".

### 7. Set up this machine for live runs

- **Who:** whoever runs the evaluations. **Where:** your terminal (PowerShell).
- **How:**
  1. Install Tesseract: `winget install UB-Mannheim.TesseractOCR`. Add `C:\Program Files\Tesseract-OCR` to `PATH`, open a new terminal, and check with `tesseract --version`.
  2. Set the API key for the session only, never in a file: `$env:OPENAI_API_KEY = "<key>"`.
  3. Install packages: `python -m pip install -r services/ai/requirements-test.txt pytest`.
  4. Data: already downloaded. If you use another machine, run `python -m eval.harness fetch --split dev` and `python -m eval.harness fetch --split train`.
- **Done when:** `python -m pytest services/ai/tests tests` passes and `tesseract --version` prints a version.
- **Status 2026-12-29:** Tesseract 5.4.0 is installed on Gal's machine and added to the user PATH (open a new terminal). The CORD dev and train data are downloaded. Still to do: set `OPENAI_API_KEY`.
- **Finding to predict on:** in a smoke test on 3 *train* receipts, Tesseract read only 2–17 lines and found no total on any of them. Write your expected baseline score in the prediction (task 8) **before** the baseline run. If it is near 0, that is an expectation result for the report, and a reason to discuss whether the baseline needs image preprocessing (a team decision, recorded in the improvement log).

### 8. Write the prediction entry before the first run

- **Who:** each member who runs something (your own prediction, your own words). **Where:** [`docs/journal.md`](journal.md), in the entry for the session in which you run it.
- **How:** paste and fill in, **before** running:
  ```markdown
  **Prediction** (written before the run, 2026-12-30 HH:MM, <name>):
  `dev` total exact match ≈ __. Auto-post rate ≈ __. The 3 most common review reasons will be: __, __, __.
  The baseline (Tesseract + regex) will reach total exact match ≈ __. Cost per receipt ≈ $__; p95 latency ≈ __ s.

  **Observed** (after the run, link to eval/runs/...): ...

  **What I believed that was wrong:** ...
  ```
  Commit the prediction **before** the run (`git commit -m "Prediction before dev run (<name>)"`). The commit time is your evidence.

### 9. Commit and tag the contract (`m2-contract`)

- **Who:** the evaluation owner, after tasks 1–8. **Where:** git.
- **How:**
  ```bash
  git add eval/ docs/adr/0008-threshold-derivation.md .github/CODEOWNERS
  git commit -m "Freeze the M2 threshold contract"
  git tag m2-contract
  git push origin gal-branch --tags
  ```
  Merge to `main` through a PR, so the reviewer approves the contract.
- **After this:** any threshold change is an amendment in [`eval/contract-changes.md`](../eval/contract-changes.md).

### 10. Record the regression cassettes (after the tag)

- **Who:** the evaluation owner. **How:** `python -m eval.harness regression --mode live --n 5 --record`, then commit `eval/sets/regression/cassettes/` and the run folder. From then on, CI replays them on every PR ([gating policy](../eval/gating.md)).

### 10b. Run the red-team set

- **How:** `python -m eval.harness run --system pipeline --split redteam`. Write a short prediction first: how many of the 22 will be wrongly auto-posted? Results are scored apart from quality.

### 10. Run the baseline on `dev`

- **Who:** the evaluation owner. **Where:** results go to `eval/runs/baseline-dev-<date>/`.
- **How:** `python -m eval.harness run --system baseline --split dev`, then commit the run folder.

### 11. Run the full `dev` evaluation of the pipeline

- **Who:** the evaluation owner, after the prediction (task 8) and the tag (task 9).
- **How:**
  1. Drift check first: `python -m eval.harness run --system pipeline --split dev-slice --label drift-check`. Compare it with the 2026-12-26 selection run (20/20 totals).
  2. `python -m eval.harness run --system pipeline --split dev --label uncompiled` (100 receipts, ≈ 15–20 min, less than $1).
  3. `python -m eval.harness compare eval/runs/baseline-dev-<date> eval/runs/pipeline-dev-<date>-uncompiled` gives the paired difference for claim C4.
  4. Commit the run folders, then fill *Observed* and *What I believed that was wrong* in the journal.

### 12. Draft the rubric from about 20 real outputs

- **Who:** the two labellers together. **Where:** `eval/judge/rubric.md` (new).
- **How:** read 20 receipts in `items.jsonl` of the dev run (each line has the decision, category and extraction). Write criteria for **expense category** and **auto-post vs. needs review**, each with a scale and an anchored example (row number). Commit it as *rubric v1*.

### 13. Label 30 items blind, then compute κ

- **κ command (ready):** `python -m eval.harness kappa eval/judge/labels/<a>.csv eval/judge/labels/<b>.csv --column category --first 30`, and again with `--column decision`.

- **Who:** two members, **separately**, with no AI and no discussion. **Where:** `eval/judge/labels/<name>.csv` (one file each, with your name and the date at the top).
- **How:** the same 30 receipts for both, columns `row,category,decision,note`. Commit each file before you look at the other one. Then compute Cohen's κ. Ask me for a small script, but the labels must be yours.

### 14. Resolve disagreements, revise the rubric, label to 100

- **Who:** both labellers together. **Where:** `eval/judge/agreement.md`, `eval/judge/rubric.md` (v2), `docs/glossary.md`.
- **How:** for each disagreement, find the rubric sentence that allowed both readings, and fix it. Add the settled terms to the glossary with a link. Then each labeller continues alone to 100 items, and you compute κ again.

---

## Full tracker

### Step 1: Build the AI component

| Status | Task | Deliverable / where | Owner |
|---|---|---|---|
| ✅ | Typed Pydantic contracts for receipts, line items, categories and decisions; exact decimals; missing ≠ zero | `services/ai/contracts.py` (#5) | Aviv, Ido |
| ✅ | First DSPy signatures written as a team, without AI | `services/ai/signatures.py`, commit `90c8d17` (#8) | Aviv, Ido |
| ✅ | First retry and fallback policy, without AI | `docs/m2-retry-fallback-policy.md`, commit `6b70139` (#8) | Aviv, Ido |
| ✅ | Agent critique and the revised v2 versions | `docs/m2-signatures-policy-critique.md`, `signatures_v2.py`, `m2-retry-fallback-policy-v2.md` (#8) | Aviv, Ido |
| ✅ | Image extraction with a VLM; every response validated | `services/ai/vlm.py`, `extraction.py` | |
| ✅ | Deterministic arithmetic checks | `services/ai/arithmetic.py` | |
| ✅ | Bounded arithmetic retries with the exact mismatch | `services/ai/extraction.py` | |
| ✅ | Tesseract + regex second reader (total, date) | `services/ai/ocr.py` | |
| ✅ | All five auto-post checks, with every failed reason | `services/ai/gates.py` | |
| ✅ | Categorization: map first, LLM only on no match | `services/ai/categorization.py` | |
| ✅ | Pipeline; no model SDK in domain code | `services/ai/pipeline.py` | |
| ✅ | OpenTelemetry span per model call (model, tokens, cost, latency, retry index) | `services/ai/vlm.py` (#11) | |
| ✅ | Tests for every deterministic step and degraded mode, stub LM | `services/ai/tests/` (#10). Verified 2026-12-29: all pass | |
| ✅ | `pyright` clean | Verified 2026-12-29: 0 errors (#5) | |
| ✅ | Decomposition document and degradation table | [`m2-decomposition.md`](m2-decomposition.md) (#6, #7) | |

### Step 2: Evaluation suite (before the first full `dev` run)

| Status | Task | Deliverable / where | Owner |
|---|---|---|---|
| ✅ | Decide the split mapping: train 800 / dev 100 / test 100 | [ADR-0005 amendment](adr/0005-dataset-fetch-instead-of-repo-snapshot.md) | Gal |
| ✅ | Decide the model pin while no dated snapshot exists | [ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md#snapshot-pinning-for-m2) | Gal |
| ✅ | Harness: one command, logs inputs/outputs/context, writes metrics, CIs, slices, cost, latency | [`eval/harness/`](../eval/harness/), `tests/test_eval_harness.py` (#18) | Gal |
| ✅ | Contract amendments file | [`eval/contract-changes.md`](../eval/contract-changes.md) (#17) | Gal |
| ✅ | Datasheet (team-approved 2026-12-29) | [`eval/datasheet.md`](../eval/datasheet.md) (#14) | Gal (reviewer Aviv) |
| ✅ | Claims table (team-approved 2026-12-29) | [`eval/claims.md`](../eval/claims.md) (#15) | Gal (reviewer Aviv) |
| ✅ | Threshold contract (numbers team-approved 2026-12-29) | [`eval/contract.yaml`](../eval/contract.yaml) (#16) | Gal (reviewer Aviv) |
| ✅ | Threshold-derivation ADR, with the team's alternative (98% as Must) | [ADR-0008](adr/0008-threshold-derivation.md) (#3) | team |
| ✅ | CODEOWNERS for the contract (enable *Require review from Code Owners* on GitHub) | [`.github/CODEOWNERS`](../.github/CODEOWNERS) | Gal |
| ⬜ | Instructor answer on the snapshot | ADR-0006. Do next 3 | |
| ✅ | Temperature decision: provider default, same as the selection run | `contract.yaml` | Gal |
| ✅ | Seed the Item Category Map from train: 111 mapped, 39 left blank; Bags and Fees added as list v2 | [`eval/config/item-category-map.csv`](../eval/config/item-category-map.csv), [OpenSpec change](../openspec/changes/m2-category-list-v2/proposal.md) | team |
| ⬜ | Human-verified date/currency sample | `eval/sets/date-currency/dev.csv`. Do next 6 | |
| ✅ | **Commit the contract and tag `m2-contract`** — tagged at `2d73e20` | git. Do next 9 | |
| 🟡 | Baseline through the same harness on `dev`, with CIs, cost, latency; explain the gap to published numbers — run done: 2/98 totals; the gap to published numbers still needs explaining | `eval/runs/baseline-dev-<date>/` (#12, #13). Do next 10 | |
| ✅ | Regression set: 8 must-pass cases; *n* runs and pass counts come from the live run | [`eval/sets/regression/`](../eval/sets/regression/) (#20*). Cassettes: record after the tag (Do next 10) | Gal |
| ✅ | Red-team set: 22 adversarial receipts, each with the property it tests. Team: review it and add one attack of your own | [`eval/sets/redteam/`](../eval/sets/redteam/README.md) (#21*) | Gal |
| ✅ | Gating policy, plus a CI job with pass/fail/inconclusive and replay cassettes | [`eval/gating.md`](../eval/gating.md), [`.github/workflows/eval-gate.yml`](../.github/workflows/eval-gate.yml) (#19*) | Gal |

*Items marked \* are starred in the spec. If time runs out, cut these first.*

### Step 3: Team-labelled dimension and judge

The dimension is **expense category** and the **auto-post vs. needs review** decision. The order below is graded through commit history (§4.4).

| Status | Task | Deliverable / where | Owner |
|---|---|---|---|
| ✅ | Draft the rubric from ~20 real outputs; commit v1 | `eval/judge/rubric.md` (#23). Do next 12 | |
| ✅ | Two members label the same 30 items **alone** — Gal and Ido, in `labels/round1/` | `eval/judge/labels/<name>.csv` (#24). Do next 13 | |
| 🟡 | κ on the first 30 — category 0.171, decision 0.000; draft report | `eval/judge/agreement.md` | |
| ✅ | Resolve disagreements; revise the rubric; commit v2 | `eval/judge/rubric.md` (#23). Do next 14 | |
| ✅ | Glossary terms settled by the disagreements, with links | `docs/glossary.md` (#2) | |
| 🟡 | Label up to ≥ 100 items each; κ again — 100 each; category κ 0.452 on round 2; decision recheck by Gal, agreed by Ido | `eval/judge/labels/` (#24) | |
| 🟡 | Agreement report | `eval/judge/agreement.md` (#25) | |
| ✅ | **Only then:** the judge program; judge model ≠ generator, or explain why | `eval/judge/` (#26) | |
| ✅ | Tune on part of the labels; calibrate on the rest | `eval/judge/calibration.md` (#27) | |
| 🟡 | Judge-design ADR | `docs/adr/0010-judge-design.md` (#3) | |

### Step 4: Optimize, run and experiment

| Status | Task | Deliverable / where | Owner |
|---|---|---|---|
| ✅ | Drift check: re-run the 20-receipt `dev-slice` — 20/20 | `eval/runs/pipeline-dev-slice-<date>-drift-check/`. Do next 11 | |
| ✅ | Full `dev` run, uncompiled program (prediction first) — plus the rerun with the amended posting rules | `eval/runs/pipeline-dev-<date>-uncompiled/` (#22). Do next 11 | |
| 🟡 | Categorize the first failures yourselves, before any agent — Gal and Aviv, 12 mismatches; open questions in the log | `improvement-log.md` (failure taxonomy) | |
| ✅ | Optimize the DSPy program (BootstrapFewShot) on `train`; save the artifact and its cost; note instructions that contradict the spec — 2 examples, USD 0.0014 | `artifacts/` (#9) | |
| ✅ | Paired comparison: compiled vs uncompiled on the same `dev` receipts — +1.0 pp totals; choose the submitted program | `eval/runs/`, `python -m eval.harness compare` (#22) | |
| 🟡 | Hook experiment: no retry vs arithmetic retry (hypothesis and prediction first) — run done; conclusion missing | `docs/m2-hook-experiment.md` (#31). Use `--max-retries 0` vs `2` | |
| ⬜ | Prediction, then `test` **once** with the submitted program | `python -m eval.harness fetch --split test --confirm-test`, then `run ... --split test --confirm-test` | |

### Step 5: Report and update documents

| Status | Task | Deliverable / where | Owner |
|---|---|---|---|
| 🟡 | Evaluation report, all 11 sections of §4.5 — facts drafted; `TEAM:` fields open | `docs/m2-eval-report.md` (#28) | |
| ⬜ | Update OpenSpec for the AI component and evaluation; mark untouched M1 requirements | `openspec/` (#1) | |
| ✅ | ADR: provider and model choice | [ADR-0006](adr/0006-model-provider-low-cost-hosted-vlm.md) (#3) | |
| ⬜ | ADR: decomposition of the AI component | `docs/adr/0011-ai-decomposition.md` (#3) | |
| ⬜ | ADR: threshold derivation (finalize the draft) | [ADR-0008](adr/0008-threshold-derivation.md) (#3) | |
| 🟡 | ADR: judge design | Step 3 (#3) | |
| ⬜ | Verifiability: each AI requirement → claim, ladder rung, eval artifact | `docs/verifiability.md` (#4) | |
| ⬜ | Glossary: degraded modes, rubric labels, failure categories | `docs/glossary.md` (#2) | |
| ⬜ | First versions: critique link, accepted **and rejected** changes | `docs/m2-first-versions.md` (#8) | |
| ⬜ | Datasheet: train and test label audits | `eval/datasheet.md` | |

### Step 6: Process records and submission

| Status | Task | Deliverable / where | Owner |
|---|---|---|---|
| ⬜ | Journal entry for the 2026-12-29 session (Gal), with minutes and the history link | `docs/journal.md` (#29) | Gal |
| ⬜ | Export every agent session verbatim | `history/YYYY-MM-DD-<name>.md` (#32) | Everyone |
| ⬜ | Journal: one entry per session, team sessions included; a prediction before every run | `docs/journal.md` (#29) | |
| 🟡 | Improvement log | `improvement-log.md` (#30) | |
| ⬜ | Ownership and handover: who owned what in M1 and M2, the rotated area, handover Q&A | `docs/m2-ownership.md` (#33) | |
| ⬜ | One reflection per student, all 7 parts, every claim linked | `docs/reflections/m2-<name>.md` (#34) | Each student |
| 🟡 | Index: every document, with an owner and a different reviewer — owners and reviewers missing | `docs/m2-index.md` | |
| ⬜ | Walk through [Milestone_2.md §7](../Instructions/Milestone_2.md#7-submission-checklist) | | |
| ⬜ | Push, merge, and tag the submitted commit `m2` | git | |

---

## Example: why arithmetic alone is not enough

Suppose a receipt shows a latte for 30,000 IDR, a sandwich for 50,000 IDR, tax of 8,000 IDR and a total of 88,000 IDR. The model reads the total as 85,000 IDR.

| Extraction | Arithmetic | Interpretation |
| --- | --- | --- |
| First attempt | 80,000 + 8,000 != 85,000 | The mismatch triggers a retry. |
| Retry corrects the total | 80,000 + 8,000 = 88,000 | Genuine repair: the amounts match the image. |
| Retry changes the tax | 80,000 + 5,000 = 85,000 | False repair: the numbers add up but the receipt is still wrong. |

Compare retry results against independently verified values, not just the arithmetic check. The harness reports both (`genuine_repair`, `false_repair`).

## Offline test cases

| Scenario | Expected behavior under the M1 specification |
| --- | --- |
| All five checks pass on the first extraction | Auto-post. |
| A required field is missing | Route to review with `incomplete`. |
| The model response fails schema validation | Route to review with `validation_failed`. |
| Arithmetic still fails after the retry limit | Route to review with `arithmetic_failed`. |
| Arithmetic passes only after a retry | Route to review until retry promotion is enabled. |
| Model calls time out repeatedly | Route to review with `extraction_failed` after the attempt limit. |
| Tesseract finds conflicting totals, or a different currency | Route to review with `second_reader_mismatch`. |
| Tesseract finds neither field | Mark the check not applicable. Do not block posting. |
| At least one item matches the map | Choose by matched spend without calling the category model. |
| No item matches the map | Call the text model and flag the category for confirmation. |
| Category call fails or returns an invalid category | Use `UNCATEGORIZED` without blocking posting. |
| The same inputs and settings are evaluated twice | Return identical decisions and reasons. |

## References

- [Milestone 2 requirements](../Instructions/Milestone_2.md)
- [ReceiptLens design](../openspec/changes/m1-receipt-ledger-requirements/design.md)
- [Arithmetic retry experiment](verifiability.md#6-project-hook-arithmetic-guided-retry)
- Harness help: `python -m eval.harness --help`
