# Domain Model

The domain model for ReceiptLens M1. It names the entities of the domain core, how they relate, and the invariants that must always hold. Terms follow [docs/glossary.md](glossary.md). The requirements are in the [M1 specs](../openspec/changes/m1-receipt-ledger-requirements/specs/).

The course P1 focus lists five entities: Receipt, LineItem, Merchant, LedgerEntry and Correction. ReceiptLens uses four of them. **Merchant is excluded** (see [Excluded: Merchant](#excluded-merchant)).

This is a conceptual model. It does not fix table names, API shapes or storage. Where a code name exists in the glossary or design, it is shown.

## Overview

```mermaid
classDiagram
    direction LR

    class Receipt {
        receipt_id
        image
        uploaded_at
        status
    }
    class Extraction {
        attempt_index
        date?
        currency?
        subtotal? tax? service_charge? discount?
        total?
        validation_result
        tokens_used
    }
    class LineItem {
        name
        normalized_name
        quantity?
        unit_price?
        line_total
    }
    class SecondReaderResult {
        total?
        date? (or not found)
    }
    class Decision {
        outcome
        gate_results
        retry_count
    }
    class CategoryAssignment {
        category
        source
        needs_confirmation
    }
    class LedgerEntry {
        posted event
        posted values
        decided_by
        reviewer?
        arithmetic_override
        replaces?
    }
    class Reversal {
        reversed event
        reverses
    }
    class CategoryConfirmed {
        category_confirmed event
        confirms
        category
    }
    class Correction {
        kind
        field changes (original, corrected)
    }
    class ItemCategoryMapping {
        normalized_name
        category
    }

    Receipt "1" *-- "0..*" Extraction : attempts
    Extraction "1" *-- "0..*" LineItem
    Receipt "1" *-- "0..1" SecondReaderResult
    Receipt "1" *-- "0..1" Decision
    Receipt "1" *-- "0..1" CategoryAssignment
    Receipt "1" -- "0..*" Correction
    Receipt "1" -- "0..*" LedgerEntry : posted as
    LedgerEntry "1" -- "0..1" Reversal : cancelled by
    LedgerEntry "1" -- "0..*" CategoryConfirmed : recategorized by
    Correction "0..1" -- "0..1" Reversal : causes
    Correction "0..1" -- "0..1" LedgerEntry : replacement
    ItemCategoryMapping ..> CategoryAssignment : decides (item_table)
```

`?` marks a field that may be absent. Absent is a real value, not zero (see INV-E3).

## Entities

### Receipt (aggregate root)

The purchase record for one uploaded image. It exists from upload onward, before any extraction or posting. All other per-receipt data (extractions, second-reader result, decision, category, corrections) belongs to one receipt.

- **Identity:** `receipt_id`, assigned at upload.
- **Holds:** the original image (stored byte-identical), upload time, status, all extraction attempts, the second-reader result, the auto-post decision, the category assignment, its review outcome, and a short error message when processing failed (`extraction_failed`).
- **Not a Ledger Entry:** a receipt in the review queue, or a rejected receipt, has no ledger entry.

### LineItem (value object, part of an Extraction)

One purchased item: name, optional quantity and unit price, and line total. The normalized name is derived deterministically from the name (design decision 8). Line items have no identity of their own and no life outside their extraction. They are not posted to the ledger separately.

### LedgerEntry (immutable event)

One `posted` event in the [Expense Ledger](glossary.md#expense-ledger) (`ledger_events`, event type `posted`). It records the posted values and their provenance:

- the receipt identifier and image reference
- the posted values (date, currency, total and the amount components, line items)
- `decided_by`: `auto_posted` or `human_approved`, and the reviewer for `human_approved`
- `arithmetic_override`: true when a reviewer acknowledged an arithmetic failure and approved anyway
- the gate results and retry count
- the category and its category source
- for a replacement posting, a reference to the posting it replaces and its reversal

A **Reversal** (`ledger_events`, event type `reversed`) is a separate event that cancels one posting's contribution to totals. It is not a LedgerEntry.

A **CategoryConfirmed** event (`ledger_events`, event type `category_confirmed`) records a human category confirmation for one posting. It does not change, reverse or repost the amounts. Reports by category use the latest confirmed category of each posting, or the posting's own category if none was confirmed.

Ledger totals, balances and reports by category are projections computed from all `posted`, `reversed` and `category_confirmed` events.

### Correction (record of a human change)

A recorded change that keeps both the original and the corrected value of each changed field. It has two kinds, depending on whether the receipt was already posted:

| Kind | When | Effect on the ledger |
|------|------|----------------------|
| `review_edit` | A reviewer edits fields of a receipt in the review queue and approves it | One new LedgerEntry with the edited values. Review outcome `approved_edited` |
| `posted_correction` | A user changes values of a receipt that is already posted | A Reversal of the current posting, then (if needed) a replacement LedgerEntry linked to both |

Not corrections:

- An **Arithmetic Retry** result. A model's revised extraction is a suggestion and is stored as another Extraction attempt.
- A **Category Confirmation**. It is a separate action. For a posted receipt it appends a `category_confirmed` event and does not reverse or repost the ledger entry (see decision D3).

### Supporting concepts

These are needed to state the invariants. They are defined in the glossary and are not new entities in the P1 sense.

| Concept | Role | Glossary |
|---------|------|----------|
| Extraction | One VLM attempt for a receipt. Attempt 0 is the first extraction; attempts 1..n are arithmetic retries | [Extraction](glossary.md#extraction), [Arithmetic Retry](glossary.md#arithmetic-retry) |
| SecondReaderResult | Tesseract-plus-regex total and date, each a value or "not found" | [Second Reader](glossary.md#second-reader) |
| Decision | The gate evaluator's output: one result (pass, fail, not applicable) per gate, and the outcome | [Gate](glossary.md#gate) |
| CategoryAssignment | One expense category (or `UNCATEGORIZED`) and its category source | [Expense Category](glossary.md#expense-category), [Category Source](glossary.md#category-source) |
| ItemCategoryMapping | One entry in the Item Category Map: normalized name to category | [Item Category Map](glossary.md#item-category-map) |
| User settings | Base currency and auto-post amount threshold. M1 has one user | [Gate](glossary.md#gate) |

## Relationships

- A **Receipt** has zero or more **Extraction** attempts, ordered by attempt index. Zero happens only when processing failed (`extraction_failed`). The last valid attempt is the one evaluated by the gates and shown to the reviewer as the suggestion.
- An **Extraction** contains zero or more **LineItems**. Zero is possible but fails the completeness gate.
- A **Receipt** has at most one **SecondReaderResult** and at most one **Decision** for its current extraction.
- A **Receipt** has zero or more **LedgerEntries** over time, but **at most one active posting** (a posting not cancelled by a Reversal) at any time.
- A **LedgerEntry** is cancelled by at most one **Reversal**, and can have zero or more **CategoryConfirmed** events. The latest one gives its reporting category.
- A `posted_correction` **Correction** causes exactly one Reversal and at most one replacement LedgerEntry.
- **Category Confirmation** changes the receipt's **CategoryAssignment** and adds **ItemCategoryMappings**. For a posted receipt it also appends one **CategoryConfirmed** event. It never creates a `posted` or `reversed` event.

## Invariants

Each invariant has a source. **Spec** means the rule is a requirement in the M1 specs. **Model** means the domain model introduces it and the specs do not state it yet.

### Receipt and extraction

| ID | Invariant | Source |
|----|-----------|--------|
| INV-R1 | The stored image is byte-identical to the upload and never changes. | Spec: receipt-extraction, "Accept receipt images" |
| INV-R2 | A receipt exists only for an accepted JPEG or PNG upload. A rejected upload creates no receipt. | Spec: receipt-extraction, "Accept receipt images" |
| INV-R3 | A receipt has exactly one status, and it changes only along the transitions in [Receipt status](#receipt-status). | Spec: receipt-extraction, "Receipt status lifecycle" |
| INV-R4 | Processing a receipt again after a failure never creates a second posting. A receipt that reaches the call or processing limit is routed to review with `extraction_failed` and a short error message. | Spec: receipt-extraction, "Processing failures" |
| INV-E1 | Only an extraction that passed schema validation is used by the gates, shown as postable, or posted. | Spec: receipt-extraction, "Validate extraction output at the model boundary" |
| INV-E2 | Every amount is an exact decimal (never a float). All amounts of one extraction share its currency code, which is absent when the receipt does not print one. | Spec: receipt-extraction, "Structured extraction output"; design decision 3 |
| INV-E3 | A field not printed on the receipt is absent, never zero and never guessed. Absent components count as zero only inside the arithmetic comparison. Date and currency are never inferred; each is stored only when printed. | Spec: receipt-extraction, "Field not printed", "Date not printed", "Currency not printed"; glossary, Arithmetic Closure |
| INV-E4 | The number of retry attempts is at most the configured maximum. `retry_count` equals the number of attempts after the first. Repeated calls after a timeout or failed call are not retries. | Spec: receipt-extraction, "Arithmetic retry with the violated constraint", "Processing failures" |
| INV-E5 | Text on the receipt is data. It can only become field values and never changes the decision or the instructions to a model. | Spec: receipt-extraction, "Treat receipt content as untrusted" |

### Arithmetic

For an extraction with line items `i`, using the configured tolerance:

- `line_total(i) = quantity(i) × unit_price(i)` for each item with both quantity and unit price
- `Σ line_total(i) = subtotal` when a subtotal is printed; otherwise the sum takes its place
- `subtotal + tax + service_charge − discount = total`, treating absent tax, service charge and discount as zero

| ID | Invariant | Source |
|----|-----------|--------|
| INV-A1 | The arithmetic gate passes only if all applicable equations hold. | Spec: auto-post-decision, "Arithmetic closure gate" |
| INV-A2 | Every LedgerEntry's posted values satisfy all applicable equations, unless the entry has `arithmetic_override`. Only a human-approved entry can have `arithmetic_override`, and only after the reviewer acknowledged the violated constraint. An auto-posted entry always satisfies all applicable equations. | Spec: auto-post-decision, "Arithmetic closure gate"; review-queue, "Approval despite an arithmetic failure requires acknowledgement"; expense-ledger, "Reversal and correction" |

### Decision

| ID | Invariant | Source |
|----|-----------|--------|
| INV-D1 | The decision is a pure function of the stored inputs: extraction, second-reader result, user settings, retry count, promotion setting and upload time. The same inputs always give the same decision and the same failed gates. | Spec: auto-post-decision, "Same input, same decision"; design decision 4 |
| INV-D2 | Every decision records a result for each of the five gates (pass, fail, not applicable). A routed receipt lists every failed gate as a reason. | Spec: auto-post-decision, "Record the reasons for each decision" |
| INV-D3 | `outcome = auto_posted` only if no gate failed, and either `retry_count = 0` or retry promotion is enabled. | Spec: auto-post-decision, "Auto-post only when every gate passes", "Retried results go to review until promoted" |
| INV-D4 | No model confidence score is an input to the decision. The expense category is not a gate. | Spec: auto-post-decision; expense-categorization, "Categorization does not block posting" |
| INV-D5 | The amount gate passes only if the total is in the user's base currency and at or below the user's threshold. | Spec: auto-post-decision, "User amount threshold gate" |
| INV-D6 | The completeness gate fails when the currency is absent. A receipt without a printed currency is never auto-posted. | Spec: auto-post-decision, "Field completeness gate" |

### Review and correction

| ID | Invariant | Source |
|----|-----------|--------|
| INV-Q1 | A receipt with `outcome = review` stays in the review queue until it is resolved as `approved_unchanged`, `approved_edited` or `rejected`. | Spec: review-queue, "Queue receipts that need review" |
| INV-Q2 | A rejected receipt has no LedgerEntry. | Spec: review-queue, "Reject" |
| INV-Q3 | A receipt is resolved at most once in the review queue. | Spec: review-queue, "Approve, edit or reject" |
| INV-C1 | A Correction records, for each changed field, both the original and the corrected value. The original value is never lost. | Spec: review-queue, "Edit then approve"; expense-ledger, "Reversal and correction" |
| INV-C2 | A `review_edit` exists only together with an `approved_edited` resolution. A `posted_correction` exists only for a receipt with an active posting. | **Model** |
| INV-C3 | An Arithmetic Retry result is never recorded as a Correction. | Glossary: Correction |

### Ledger

| ID | Invariant | Source |
|----|-----------|--------|
| INV-L1 | Ledger events are append-only. No `posted`, `reversed` or `category_confirmed` event is edited or deleted. | Spec: expense-ledger, "Append-only postings" |
| INV-L2 | Every LedgerEntry has full provenance: receipt and image, posted values, `decided_by` (with reviewer for `human_approved`), `arithmetic_override`, gate results, retry count, category and category source. | Spec: expense-ledger, "Posting provenance" |
| INV-L3 | A LedgerEntry exists only for a receipt whose decision was `auto_posted` or whose review was approved, or as the replacement in a `posted_correction`. | Spec: auto-post-decision, review-queue; expense-ledger, "Reversal and correction" |
| INV-L4 | A Reversal refers to exactly one existing posting. A posting is reversed at most once. | Spec: expense-ledger, "Reversal and correction" |
| INV-L5 | A receipt has at most one active posting (a posting with no reversal). A replacement posting is appended only after the reversal of the posting it replaces. | Spec: expense-ledger, "Reversal and correction" (the order of reversal and replacement is **Model**) |
| INV-L6 | Every reported total, balance and report by category is computed from `posted`, `reversed` and `category_confirmed` events, and recomputing from the full history gives the same result. | Spec: expense-ledger, "Ledger totals derive from events" |
| INV-L7 | A `category_confirmed` event refers to exactly one posting and never changes its amounts. Reports by category use the latest confirmed category of each active posting, or the posting's own category if none was confirmed. | Spec: expense-ledger, "Category confirmation event" |
| INV-L8 | A monthly list or CSV export contains only active postings, and its totals equal the totals derived from the events. | Spec: expense-ledger, "Ledger query and export" |

### Categorization

| ID | Invariant | Source |
|----|-----------|--------|
| INV-K1 | A receipt has exactly one category from the versioned category list, or `UNCATEGORIZED`. No component creates a category outside the list. | Spec: expense-categorization, "Fixed category list" |
| INV-K2 | `source = item_table` if and only if at least one line item matched the Item Category Map. In that case the LLM was not called. | Spec: expense-categorization, "Item Category Map first" |
| INV-K3 | `source = llm` only with a valid category from the list. `UNCATEGORIZED` always has `source = none`, and `source = none` always means `UNCATEGORIZED`. | Spec: expense-categorization, "LLM fallback when no item matches" |
| INV-K4 | A receipt with `source = llm` or `source = none` is flagged for category confirmation. The flag never blocks posting. | Spec: expense-categorization, "Categorization does not block posting" |
| INV-K5 | A normalized name maps to at most one category in the Item Category Map. A confirmation never overwrites an existing mapping to a different category. The system reports the conflict. | Spec: expense-categorization, "Learn from human confirmation" |
| INV-K6 | The LLM receives only line-item names and the category list, never the image. | Spec: expense-categorization, "LLM fallback when no item matches" |

## Receipt status

Defined in receipt-extraction, "Receipt status lifecycle". Each receipt has exactly one status.

```text
pending --> processing --> auto_posted
   ^            |
   |            +--> in_review --> posted
   |            |              \-> rejected
   +------------+  (worker crash: the job returns to the queue)
```

| Status | Meaning |
|--------|---------|
| `pending` | Uploaded and waiting in the queue |
| `processing` | A worker is extracting and evaluating the gates |
| `auto_posted` | Posted without a human |
| `in_review` | In the review queue, including `extraction_failed` receipts |
| `posted` | Approved by a reviewer and posted |
| `rejected` | Rejected by a reviewer. No posting |

A later reversal, replacement or category confirmation of a posted receipt does not change its status.

## Excluded: Merchant

The course P1 model includes **Merchant**. ReceiptLens does not, by decision [ADR-0002](adr/0002-merchant-not-used.md):

- CORD v2 masks merchant names, so no requirement that uses merchant can be evaluated on our dataset.
- Merchant is **not** a required field of the completeness gate (auto-post-decision spec, "No merchant" scenario).
- Categorization does not use merchant ([ADR-0003](adr/0003-categorization-item-table-with-llm-fallback.md)); duplicate detection, which would need it, is out of scope ([ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md)).
- Consequence: no entity, attribute, invariant or gate refers to merchant. If a VLM returns a merchant name, it is not stored as a domain field.

Revisit when we have enough of our own receipts with unmasked merchant names (ADR-0002).

## Open questions

These came from writing the model against the M1 specs. Each one is linked to a Milestone 1 correction where one exists. The team's answers are in [Decisions on the open questions](#decisions-on-the-open-questions).

| ID | Question | Linked to |
|----|----------|-----------|
| Q2 | Can a reviewer approve an unchanged receipt that failed the arithmetic gate? INV-A2 assumes no; the review-queue spec only blocks *edited* receipts. | Spec gap |
| Q3 | After a Category Confirmation on a posted receipt, which category do ledger reports use: the one recorded on the LedgerEntry, or the confirmed one? Changing the posting would need a reversal and replacement. | Spec gap |
| Q4 | Status names, transitions, and what happens on model timeout or worker crash. | F14 |

## Decisions on the open questions

Decided by the team on 2026-12-23. The specs and the invariants above are updated to match.

| ID | Decision | Consequence | Updated |
|----|----------|-------------|---------|
| D1 (F3) | Neither currency nor date is inferred. Each is stored only when printed; a missing date or currency fails completeness. The future-date gate compares the printed date with the upload date in `Asia/Jakarta` for the M1 CORD evaluation. | CORD has no dedicated date or currency labels. Score those fields only on a separately human-verified sample; do not treat missing CORD labels as proof that a field is absent. Report the resulting auto-post coverage limitation. | receipt-extraction, "Structured extraction output"; auto-post-decision, "Field completeness gate", "No future date gate"; INV-E3, INV-D6; [dataset scoring policy](dataset.md#scoring-policy-for-unlabelled-fields) |
| D2 (Q2) | A reviewer **can approve** a receipt that fails the arithmetic gate, unchanged or edited, because the cause can be a discount or tax that the extraction missed. The system shows the violated constraint, and the reviewer must acknowledge it. | The posting is marked `arithmetic_override`, so auditors can find it and precision reports can separate it. Auto-posting still always requires arithmetic closure. | review-queue, "Approval despite an arithmetic failure requires acknowledgement" (replaces "Edited values must satisfy the arithmetic gate"); expense-ledger, "Posting provenance"; INV-A2 |
| D3 (Q3) | Reports use the **confirmed** category. | A confirmation on a posted receipt appends a `category_confirmed` ledger event. The posting is not reversed or posted again, and reports stay rebuildable from events. | expense-ledger, "Category confirmation event", "Ledger totals derive from events"; expense-categorization, "Learn from human confirmation"; design decision 7; INV-L7 |
| D4 (Q4) | A small lifecycle and failure handling (F14): six statuses; a failed or timed-out model call gets at most 2 attempts in total; a receipt whose worker crashes gets at most 3 processing attempts. After that the receipt goes to review with `extraction_failed` and a short error message, for example "Model call timed out after 2 attempts". The reviewer enters the fields or rejects the receipt. Processing again never creates a second posting. A monthly ledger list and CSV export cover the query and export part of F14. | Failures never lose a receipt and never block the queue. No new statuses or alerting beyond the error message. | receipt-extraction, "Receipt status lifecycle", "Processing failures"; review-queue, "Extraction failed" scenario; expense-ledger, "Ledger query and export"; design decision 9; INV-R3, INV-R4, INV-L8 |
