# Team Journal: ReceiptLens

## M2 work-record completeness

For each new session, record the active minutes for every member, including solo work, and link each member's verbatim AI-session export (or write `none`). The existing M1 entries record team start/end times and attendees but not individual active time or export paths. Those historical details are not reconstructed or inferred.

### 2026-12-08 — Verifiability review and M1 requirement fixes

| Field   | Value                  |
|---------|------------------------|
| Date    | 2026-12-08             |
| Start   | 12:30                  |
| End     | 14:00                  |
| Members | Aviv, Gal (absent: Ido) |
| Type    | review                 |

#### Planned
- Review the previous session's action: document each spec requirement's claim and validation method in [verifiability.md](verifiability.md).
- Check verifiability.md against the specs and the M1 requirements, and fix the gaps found.

#### Achieved
- [x] Reviewed [verifiability.md](verifiability.md) against the five capability specs, the design and the M1 instructions; all 29 requirements were covered and titles matched.
- [x] Added the covered spec scenarios to each verifiability entry (52 scenarios in total).
- [x] Fixed the reference to the retry-strategy comparison, which pointed to text no longer in the journal; it now points to the proposal's scope decisions (verifiability.md and design.md, decision 5).
- [x] Added currency to the required fields in [ADR-0002](adr/0002-merchant-not-used.md) to match the completeness spec.
- [x] Applied the decisions below to the specs, [design](../openspec/changes/m1-receipt-ledger-requirements/design.md), [glossary](glossary.md) (new term: Base Currency) and verifiability.md. `openspec validate m1-receipt-ledger-requirements --strict` passes.
- [x] Documented the CORD v2 dataset version, checksums, `dev`/`test` split and sealing rule in [dataset.md](dataset.md), and the fetch-instead-of-commit decision in [ADR-0005](adr/0005-dataset-fetch-instead-of-repo-snapshot.md).
- [x] Exported the AI session histories into `history/`.

#### Blockers / Decisions
- Decision: when no subtotal is printed, the line-total sum takes its place in the arithmetic gate.
- Decision: a valid line item needs a non-empty name and a line total; quantity × unit price is checked only when both are printed. A valid date is a real calendar date, currency is an ISO 4217 code, and the total is a decimal of zero or more.
- Decision: the base currency is a user setting, default IDR.
- Decision: category confirmation adds only item names that had no match; existing mappings are never changed.
- Decision: new review reason codes `second_reader_mismatch` and `validation_failed`.
- Decision: draft thresholds — total exact match ≥ 90%, field-level F1 ≥ 85%, average model cost ≤ $0.01 per receipt, p95 upload-to-route latency ≤ 30 s (design, decision 9).
- Open: acceptable false-repair rate and minimum retry benefit (to be set in M2).
- Decision: fetch CORD v2 with a checksummed script instead of committing it (≈ 2.3 GB); `dev` = train + validation, `test` = test, sealed until W6 ([ADR-0005](adr/0005-dataset-fetch-instead-of-repo-snapshot.md)).
#### Next

| Task | Owner | Target date |
|------|-------|-------------|
| Commit and push to `milestone-1`, then submit the branch link | Gal | 8.12 |
Start the next session by reviewing this action.

### 2026-12-05 — Project glossary and ADR-0004

| Field   | Value          |
|---------|----------------|
| Date    | 2026-12-05     |
| Start   | 20:15          |
| End     | 21:45          |
| Members | Aviv, Ido      |
| Type    | meeting        |

#### Planned
- Review the previous session's actions: define the glossary and decide the ADR-0004 approach.

#### Achieved
- [x] Defined the [project glossary](glossary.md) and documented the accepted second-reader approach in [ADR-0004](adr/0004-second-reader-as-auto-post-signal.md) ([commit b0beb12](https://github.com/aviveli/ReceiptLens-Project/commit/b0beb12ea4d9f81bded877f1ca7dd359cabfdecd)).

#### Blockers / Decisions
- Use OCR total/date disagreements to trigger review; missing OCR values do not block auto-posting if the other rules pass ([ADR-0004](adr/0004-second-reader-as-auto-post-signal.md)).

#### Next

| Task | Owner | Target date |
|------|-------|-------------|
| Document each spec requirement's claim and validation method in [verifiability.md](verifiability.md) | Gal | 2026-12-08 |

Start the next session by reviewing this action.

### 2026-12-03 — OpenSpec requirements proposal

| Field   | Value                     |
|---------|---------------------------|
| Date    | 2026-12-03                |
| Start   | 16:30                     |
| End     | 18:45                     |
| Members | Aviv, Gal, Ido            |
| Type    | meeting   |

#### Planned
- Define the M1 scope, AI responsibilities, auto-post rules and categorization approach.

#### Achieved
- [x] Created the [OpenSpec proposal](../openspec/changes/m1-receipt-ledger-requirements/proposal.md) and [five capability specs](../openspec/changes/m1-receipt-ledger-requirements/specs/) covering extraction, auto-post, review, categorization and the ledger ([commit fbd98e2](https://github.com/aviveli/ReceiptLens-Project/commit/fbd98e2b6c8964817fcee6feab52cc3d3e5514ed)).
- [x] Discussed the project approach and documented decisions in [ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md), [ADR-0002](adr/0002-merchant-not-used.md) and [ADR-0003](adr/0003-categorization-item-table-with-llm-fallback.md).

#### Blockers / Decisions
- Excluded duplicate detection ([ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md)) and merchant data ([ADR-0002](adr/0002-merchant-not-used.md)).
- Chose item-table categorization with an LLM fallback ([ADR-0003](adr/0003-categorization-item-table-with-llm-fallback.md)); uncertain extraction results go to human review.

#### Next

| Task | Owner | Target date |
|------|-------|-------------|
| Define the project's glossary terms | Aviv and IDO | 2026-12-05 |
| Decide the second-reader approach in [ADR-0004](adr/0004-second-reader-as-auto-post-signal.md) | Aviv and Ido | 2026-12-05 |

Start the next session by reviewing this action.
