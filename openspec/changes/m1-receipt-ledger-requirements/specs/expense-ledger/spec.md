# Spec Delta

## Purpose

Keeps an append-only, auditable record of every posted expense. Every number can be traced back to its receipt image and to how it was decided, and corrections are made by reversal, never by overwriting.

## ADDED Requirements

### Requirement: Append-only postings
The ledger SHALL record each posted receipt as an immutable posting event. No posting SHALL be edited or deleted after it is written.

#### Scenario: Attempt to modify a posting
- **WHEN** any operation tries to change or delete an existing posting
- **THEN** the operation is refused and the posting is unchanged

### Requirement: Posting provenance
Each posting SHALL record:
- the receipt identifier and its image
- the posted values
- how the posting was decided (`auto_posted` or `human_approved`, with the reviewer if any)
- whether the reviewer approved it despite an arithmetic failure (`arithmetic_override`)
- the gate results
- the number of retries
- the category and its source

#### Scenario: Trace an auto-posted number
- **WHEN** an auditor inspects an auto-posted entry
- **THEN** they can see the image, all five gate results, the retry count, and the category source

### Requirement: Reversal and correction
The system SHALL correct a posting only by appending a reversal event that cancels it and, if needed, a new posting with the corrected values that refers back to the original. A posting SHALL be reversed at most once, and a receipt SHALL have at most one posting that is not reversed. A new posting SHALL pass the arithmetic closure gate or carry an acknowledged `arithmetic_override`.

#### Scenario: Correct a posted total
- **WHEN** a user corrects the total of a posted receipt from 85000 to 58000
- **THEN** the ledger contains the original posting, a reversal of it, and a new posting of 58000 linked to both
- **AND** the balance reflects 58000

### Requirement: Category confirmation event
When a human confirms or corrects the category of a posted receipt, the system SHALL append a `category_confirmed` event that refers to the posting and records the confirmed category. The posting SHALL NOT be changed, reversed or posted again. Reports by category SHALL use the latest confirmed category of each posting, or the posting's own category if none was confirmed.

#### Scenario: Confirm a different category after auto-post
- **WHEN** a receipt was auto-posted with category Groceries from the LLM, and a human confirms Food & Dining
- **THEN** the ledger contains the original posting with Groceries and a `category_confirmed` event with Food & Dining
- **AND** the report by category counts the receipt's total under Food & Dining

### Requirement: Ledger totals derive from events
Every total or balance the system reports SHALL be computed from the posting, reversal and category confirmation events. Recomputing from the full event history SHALL give the same result.

#### Scenario: Rebuild from history
- **WHEN** the ledger's totals are recomputed from the event history
- **THEN** they equal the totals currently reported

### Requirement: Ledger query and export
The system SHALL list the postings that are not reversed for a chosen month, with the total per category, and SHALL export the same postings as CSV. A reversed posting SHALL NOT appear; its replacement, if any, SHALL appear. The listed and exported totals SHALL equal the totals derived from the events.

#### Scenario: Monthly export after a correction
- **WHEN** January has postings of 88000 and 85000, and the 85000 posting was reversed and replaced by 58000
- **THEN** the January list and the CSV contain the postings of 88000 and 58000, with a month total of 146000

#### Scenario: Empty month
- **WHEN** a month has no postings
- **THEN** the list is empty, the CSV contains only the header row, and the month total is 0
