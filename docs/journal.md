# Team Journal: ReceiptLens

## M2 work-record completeness

For each new session, record the active minutes for every member, including solo work, and link each member's verbatim AI-session export (or write `none`). The existing M1 entries record team start/end times and attendees but not individual active time or export paths. Those historical details are not reconstructed or inferred.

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
