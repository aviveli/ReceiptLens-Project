# Project Glossary

Preferred domain terms for ReceiptLens, used consistently in the requirements, design, code, tests and UI. Code names below come from the current design or the course's domain model; they do not imply an existing implementation. `TBD` means no implementation identifier has been defined yet.

Entries focus on project-specific meanings and distinctions that affect behavior. Ordinary fields, technology names and settings stay in the schemas, design or verification documentation unless they need an independent definition.

### Arithmetic Closure

**Definition:** The receipt's amounts satisfy all arithmetic constraints within the configured tolerance: each line total equals quantity times unit price (when both are printed), line totals sum to subtotal, and subtotal plus tax plus service charge minus discount equals total. If no subtotal is printed, the line-total sum takes its place. Absent tax, service charge and discount count as zero for these comparisons, but remain absent in the stored extraction.

**Not to be confused with:** Schema validation -- well-formed fields can still contain inconsistent amounts.

**Avoid:** arithmetic correctness, balanced receipt

**Code name:** TBD

**Example:** Line totals sum to 80000, subtotal is 80000, tax is 8000, service charge and discount are absent, and total is 88000. The arithmetic closes.

**Related:** [[Arithmetic Retry]], [[Gate]], [[Line Item]]

**Source / decision:** [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md), "Arithmetic closure gate".

### Arithmetic Retry

**Definition:** Re-prompting the VLM with the receipt image and the violated arithmetic constraint after an extraction fails arithmetic closure. Attempts stop at the configured maximum, and the system records retry count and token consumption.

**Not to be confused with:** A transport retry -- repeating a failed API call is not an attempt to repair extracted amounts.

**Avoid:** repair loop, blind retry

**Code name:** `retry_count` (recorded count); retry operation TBD

**Example:** The first extraction has subtotal 80000, tax 8000 and total 85000. The retry prompt identifies the mismatch between 88000 and 85000.

**Related:** [[Arithmetic Closure]], [[Extraction]], [[Retry Promotion]]

**Source / decision:** [Receipt extraction spec](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md), "Arithmetic retry with the violated constraint"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 5.

### Auto-posting

**Definition:** Posting a receipt to the expense ledger without human approval when every applicable gate passes. A result that achieves arithmetic closure only after a retry also requires retry promotion to be enabled. Auto-posting is measured by **auto-post precision** (auto-posted receipts whose posted fields all match ground truth, divided by all auto-posted receipts; draft target ≥ 98%) and **auto-post rate** (auto-posted receipts divided by all accepted receipts; draft target ≥ 60%).

**Not to be confused with:** Category Confirmation -- an LLM-assigned or missing category does not block posting of the amounts, and auto-posting does not confirm that category.

**Avoid:** auto-approval, confidence-based posting

**Code name:** `auto_posted` (posting decision value)

**Example:** A first extraction passes all applicable gates and is posted without entering the review queue.

**Related:** [[Gate]], [[Ledger Entry]], [[Retry Promotion]], [[Category Confirmation]]

**Source / decision:** [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md), "Auto-post only when every gate passes"; [Expense ledger spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md), "Posting provenance"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 9 (draft targets); [Verifiability](verifiability.md), section 6 (how they are measured).

### Base Currency

**Definition:** The user's own currency, an ISO 4217 code stored as a user setting next to the auto-post amount threshold. It defaults to IDR and the user can change it. Only receipts in the base currency can pass the amount gate; amounts are never converted.

**Not to be confused with:** A receipt's currency -- the currency printed on the receipt and extracted with its amounts.

**Avoid:** home currency, default currency

**Code name:** TBD

**Example:** A user with base currency IDR uploads a USD receipt; the amount gate fails and the receipt goes to review.

**Related:** [[Gate]]

**Source / decision:** [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md), "User amount threshold gate"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 9.

### Category Confirmation

**Definition:** A human accepts or corrects a receipt's expense category, adding its unmatched normalized line-item names to the item category map; existing mappings are never changed. Receipts categorized by the LLM or left uncategorized are flagged for this action without blocking amount posting. For a posted receipt, the confirmation is appended to the ledger as a `category_confirmed` event, and reports by category use the latest confirmed category.

**Not to be confused with:** Receipt approval in the Review Queue -- category confirmation does not authorize posting of the receipt's amounts and may occur after auto-posting.

**Avoid:** receipt approval (for category confirmation), category auto-approval

**Code name:** `ledger_events` with event type `category_confirmed` (for a posted receipt); confirmation operation TBD

**Example:** An auto-posted receipt has category Groceries from the LLM. A human confirms Groceries, and its previously unmapped item name is added to the map without posting the expense again.

**Related:** [[Expense Category]], [[Category Source]], [[Item Category Map]], [[Auto-posting]], [[Review Queue]]

**Source / decision:** [Expense categorization spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md), "Categorization does not block posting" and "Learn from human confirmation".

### Category Source

**Definition:** The recorded origin of a receipt's category assignment: `item_table` for a deterministic item-map decision, `llm` for a valid model fallback, or `none` when no valid category was assigned. It supports posting provenance and reports of the share of receipts categorized by each source.

**Not to be confused with:** Expense Category -- Groceries is a classification, while `llm` describes how it was obtained; source alone does not indicate human confirmation or correctness.

**Avoid:** category confidence, category status

**Code name:** `source` (categorization values: `item_table`, `llm`, `none`); ledger provenance field TBD

**Example:** A receipt categorized as Groceries by the LLM has source `llm`; a failed fallback produces `UNCATEGORIZED` with source `none`.

**Related:** [[Expense Category]], [[Category Confirmation]], [[Item Category Map]], [[Ledger Entry]]

**Source / decision:** [Expense categorization spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md), "Item table first", "LLM fallback when no item matches" and "Measure LLM usage"; [Expense ledger spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md), "Posting provenance".

### Correction

**Definition:** A recorded change to extracted receipt fields or an existing ledger posting that preserves the original and corrected values. A review edit is recorded on approval; changing an existing posting requires a reversal and, if needed, a linked replacement posting rather than overwriting the original.

**Not to be confused with:** Arithmetic Retry -- a model's revised extraction is a suggestion, not a human correction; Category Confirmation is a separate action and is not itself a ledger reversal.

**Avoid:** overwrite, in-place ledger edit

**Code name:** TBD

**Example:** A reviewer changes an extracted total from 58000 to 85000 and approves after arithmetic closure passes; both values are recorded.

**Related:** [[Receipt]], [[Review Queue]], [[Reversal]], [[Category Confirmation]]

**Source / decision:** [Review queue spec](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md), "Approve, edit or reject"; [Expense ledger spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md), "Reversal and correction".

### Expense Category

**Definition:** The single classification assigned to a receipt from a fixed, versioned category list, or `UNCATEGORIZED` when no valid category is available. `UNCATEGORIZED` is not the category Other: Other is a valid classification, whereas `UNCATEGORIZED` means no valid assignment was obtained.

**Not to be confused with:** A line-item category mapping -- individual matched items contribute to choosing one category for the whole receipt.

**Avoid:** expense type, spending label

**Code name:** `category`; `UNCATEGORIZED` (no valid category); `CategoryClassifier` (classifier interface)

**Example:** Matched items contribute 30000 to Food & Dining and 90000 to Shopping, so the receipt's category is Shopping with source `item_table`.

**Related:** [[Item Category Map]], [[Line Item]], [[Category Source]], [[Category Confirmation]]

**Source / decision:** [Expense categorization spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md); [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decisions 2 and 8.

### Expense Ledger

**Definition:** The append-only history of expense postings, reversals and category confirmations. Reported totals, balances and reports by category derive from those events and can be rebuilt from the full history.

**Not to be confused with:** Review Queue -- a receipt awaiting approval is not yet a posted expense.

**Avoid:** receipt collection, mutable expense table

**Code name:** `ledger_events` (event table; event types `posted`, `reversed`, `category_confirmed`)

**Example:** Rebuilding balances from all posting and reversal events produces the same balances currently reported.

**Related:** [[Ledger Entry]], [[Reversal]], [[Receipt]]

**Source / decision:** [Expense ledger spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md), "Append-only postings" and "Ledger totals derive from events"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 7.

### Extraction

**Definition:** Converting a receipt image into structured fields using the VLM and validating its response against the extraction schema before downstream use. Fields not printed on the receipt remain absent rather than being guessed; date and currency are never inferred.

**Not to be confused with:** Arithmetic Closure -- schema-valid output does not prove that its amounts add up.

**Avoid:** receipt approval, OCR (for the VLM extraction)

**Code name:** `ReceiptExtractor` (extractor interface)

**Example:** An image becomes a date, currency, line items and amounts; an unprinted service charge remains absent.

**Related:** [[Receipt]], [[Line Item]], [[Arithmetic Retry]], [[Second Reader]]

**Source / decision:** [Receipt extraction spec](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md), "Structured extraction output" and "Validate extraction output at the model boundary"; [Domain model](domain-model.md#decisions-on-the-open-questions), D1.

### Gate

**Definition:** A deterministic check used to decide whether a receipt may be auto-posted, with a recorded result of pass, fail or not applicable. The five gates check arithmetic closure, field completeness, future date, amount threshold and second-reader agreement; the decision never uses model self-reported confidence. Each failed gate is recorded with its reason code: `arithmetic_failed`, `incomplete`, `future_date`, `amount_over_threshold` or `second_reader_mismatch`.

**Not to be confused with:** Retry Promotion -- retried results have an additional eligibility rule even when every applicable gate passes.

**Avoid:** confidence check, AI approval

**Code name:** `evaluate(...) -> Decision(gates, outcome)` (gate evaluator)

**Example:** A receipt in USD fails the amount gate when the user's base currency is IDR, even if its total is numerically below the threshold.

**Related:** [[Auto-posting]], [[Arithmetic Closure]], [[Second Reader]], [[Retry Promotion]]

**Source / decision:** [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md), "Auto-post only when every gate passes" and "Record the reasons for each decision"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 4.

### Item Category Map

**Definition:** The deterministic mapping from normalized line-item names to expense categories: any match selects the receipt's category by the largest summed spend among matched items, with ties broken by category-list order, and the LLM is called only if no item matches. Category confirmations add mappings only for names that had no match; existing mappings are never changed, and conflicting mappings are reported.

**Not to be confused with:** The category list -- the list defines allowed categories, while the map associates item names with them.

**Avoid:** item table, item-name table, category cache

**Code name:** `item_category_map(normalized_name, category, source, created_at)`

**Example:** `LATTE  (L)` normalizes to `latte` and matches Food & Dining; if at least one item matches, spend weighting chooses the receipt's category without an LLM call.

**Related:** [[Expense Category]], [[Line Item]], [[Category Confirmation]], [[Category Source]]

**Source / decision:** [Expense categorization spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md), "Item table first" and "Learn from human confirmation"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 8.

### Ledger Entry

**Definition:** An immutable expense posting containing the posted values and their provenance: receipt and image, posting decision, gate results, retry count, category and category source. A human-approved posting also identifies its reviewer.

**Not to be confused with:** Receipt -- a receipt can exist without a ledger entry; a reversal is a separate event rather than an expense posting.

**Avoid:** receipt record, ledger row (without specifying the event type)

**Code name:** `ledger_events` with event type `posted`

**Example:** An entry for 88000 IDR links to its receipt image and records `auto_posted`, gate results, zero retries and category source `item_table`.

**Related:** [[Expense Ledger]], [[Receipt]], [[Auto-posting]], [[Reversal]], [[Category Source]]

**Source / decision:** [Expense ledger spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md), "Append-only postings" and "Posting provenance"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 7.

### Line Item

**Definition:** One purchased item represented by its name, quantity, unit price and line total. Name and line total are required for field completeness; quantity and unit price may be absent. Its amounts participate in arithmetic closure, and its normalized name can contribute to expense categorization.

**Not to be confused with:** Ledger Entry -- a line item is part of a receipt, not a separately posted expense.

**Avoid:** product record, expense entry

**Code name:** `LineItem` ([domain model](domain-model.md#lineitem-value-object-part-of-an-extraction) name; implementation schema TBD)

**Example:** Two items at 15000 IDR each have quantity 2, unit price 15000 and line total 30000.

**Related:** [[Receipt]], [[Arithmetic Closure]], [[Item Category Map]]

**Source / decision:** [Receipt extraction spec](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md), "Structured extraction output"; [Project description](../Instructions/Project%20description.md), P1 milestone focus.

### Receipt

**Definition:** The purchase record associated with an uploaded receipt image, its extracted fields and processing state. It exists from upload onward, including while extraction is pending or human review is unresolved.

**Not to be confused with:** The receipt image -- the original image is evidence attached to the record; a Ledger Entry exists only after posting.

**Avoid:** invoice, ledger entry (for an unposted receipt)

**Code name:** `Receipt` ([domain model](domain-model.md#receipt-aggregate-root) name; implementation schema TBD)

**Example:** Uploading a JPEG creates a receipt identifier with status `pending`, before any extracted values or ledger posting exist.

**Related:** [[Extraction]], [[Line Item]], [[Review Queue]], [[Ledger Entry]]

**Source / decision:** [Receipt extraction spec](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md), "Accept receipt images"; [Project description](../Instructions/Project%20description.md), P1 milestone focus.

### Retry Promotion

**Definition:** Enabling auto-post eligibility for results that achieve arithmetic closure only after a retry, after the measured unchanged-approval share reaches the configured threshold over at least the minimum reviewed sample. Eligibility is reported first; auto-posting remains disabled for these results until promotion is explicitly enabled in configuration.

**Not to be confused with:** Approving one retried receipt -- promotion changes eligibility for qualifying retried results, not just one review outcome.

**Avoid:** automatic promotion, model confidence threshold

**Code name:** `promotion_enabled` (gate-evaluator input)

**Example:** Reviewers approve 184 of 200 retried results unchanged, meeting the draft 90% threshold and 100-review minimum. Promotion is eligible, but retried results still go to review until configuration enables it.

**Related:** [[Arithmetic Retry]], [[Auto-posting]], [[Review Queue]]

**Source / decision:** [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md), "Retried results go to review until promoted" and "Promote retry results based on measured acceptance"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decisions 4 and 9.

### Reversal

**Definition:** An appended ledger event that cancels an existing posting's contribution to totals without editing or deleting that posting. A correction can append a linked replacement posting after the reversal.

**Not to be confused with:** Rejection -- rejecting an unposted receipt creates no expense posting to reverse.

**Avoid:** deletion, refund (a separate real-world transaction)

**Code name:** `ledger_events` with event type `reversed`

**Example:** Correcting a posted total from 85000 to 58000 leaves the original posting, its reversal and a linked new posting; the resulting balance reflects 58000.

**Related:** [[Correction]], [[Expense Ledger]], [[Ledger Entry]]

**Source / decision:** [Expense ledger spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md), "Reversal and correction"; [Design](../openspec/changes/m1-receipt-ledger-requirements/design.md), decision 7.

### Review Queue

**Definition:** The collection of receipts not auto-posted that await human resolution: approval unchanged, editing followed by approval, or rejection without posting. Each entry presents the image, extraction, second-reader values and routing reasons; retried receipts also show the first and final extractions side by side.

**Not to be confused with:** Category Confirmation -- an already-posted receipt may still need its category confirmed without being blocked in this queue.

**Avoid:** human review queue, manual approval queue

**Code name:** TBD

**Example:** A receipt with reason `passed_after_retry` stays in the queue until a reviewer approves, edits and approves, or rejects it.

**Related:** [[Receipt]], [[Correction]], [[Second Reader]], [[Retry Promotion]], [[Category Confirmation]]

**Source / decision:** [Review queue spec](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md); [Expense categorization spec](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-categorization/spec.md), "Categorization does not block posting".

### Second Reader

**Definition:** The independent, non-AI Tesseract-plus-regex reader that extracts the receipt's total and date alongside the VLM. A disagreement on a found value fails the agreement gate; if neither value is found, that gate is not applicable and does not block auto-posting.

**Not to be confused with:** A second VLM run -- this reader uses OCR and deterministic parsing, not model self-consistency.

**Avoid:** second model, verifier (it does not prove the VLM correct)

**Code name:** `BaselineReader` (reader interface)

**Example:** The VLM reads total 85000 and the second reader reads 58000, so the receipt is routed to review.

**Related:** [[Extraction]], [[Gate]], [[Review Queue]]

**Source / decision:** [Receipt extraction spec](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md), "Independent second reader"; [Auto-post decision spec](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md), "Second-reader agreement gate"; [ADR-0004](adr/0004-second-reader-as-auto-post-signal.md).