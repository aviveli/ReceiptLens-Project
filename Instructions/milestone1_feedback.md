# Milestone 1 feedback summary

Source: [Milestone 1 feedback](feedback_milestone1.pdf), 16 December 2026.

The reviewers praised the clear scope and AI boundaries, testable requirements, and measurable auto-post precision and rate. They valued the distinction between genuine and false repairs, and the team's independent judgment when refining AI suggestions.

The main gaps were a missing domain model, unverified data and baseline, open design decisions, and differences between specs and ADRs.

## Corrections before Milestone 2

### Must

- **F1 — Domain model:** Define `Receipt`, `LineItem`, `LedgerEntry`, and `Correction`, with their relationships, invariants, and glossary terms. Record why `Merchant` is out of scope.
- **F2 — Dataset and baseline:** Write a checksummed CORD v2 fetch script and download the dev split. Confirm its labeled fields. Reproduce and record a published baseline on a dev slice.
- **F4 — Model and storage ADRs:** Choose the VLM and LLM provider and models. Document the alternatives, cost, and latency. Add an ADR for Postgres.

### Recommended

- **F3 — Currency, date, and scoring:** Decide whether the system can infer currency and date. Align the extraction and auto-post specs. Define scoring for fields that CORD does not label.
- **F5 — Align ADRs with specs:** Update or replace ADR-0003 and ADR-0001 to match the categorization behavior and the five auto-post signals.
- **F9 — Quality targets:** Put precision, rate, cost, and latency thresholds in the requirements. Place each major requirement on the verification ladder.
- **F10 — User stories:** Add stories for the uploader, reviewer, and auditor. Link each story's acceptance criteria to the relevant requirements.
- **F12 — Work records:** Log every work session, including solo work and each member's time. Export each member's AI sessions.
- **F14 — Lifecycle and failures:** Specify receipt status transitions, model timeout, worker crash, ledger queries, and ledger export.

### Additional items

- **F6 — Duplicate detection:** Reconsider a content hash that sends duplicate matches to review. If it remains out of scope, record measured reasons in ADR-0001.
- **F7 — Retry loop:** Set a minimum benefit and a maximum false-repair rate.
- **F8 — Second reader:** Measure how often Tesseract finds and correctly reads totals and dates on a dev slice. Use the results to revisit ADR-0004.
- **F13 — Terminology:** Use one name for the item table in the glossary and specs. Add all reason codes to the glossary's Gate entry.
