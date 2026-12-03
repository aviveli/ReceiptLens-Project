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
- the gate results
- the number of retries
- the category and its source

#### Scenario: Trace an auto-posted number
- **WHEN** an auditor inspects an auto-posted entry
- **THEN** they can see the image, all five gate results, the retry count, and the category source

### Requirement: Reversal and correction
The system SHALL correct a posting only by appending a reversal event that cancels it and, if needed, a new posting with the corrected values that refers back to the original.

#### Scenario: Correct a posted total
- **WHEN** a user corrects the total of a posted receipt from 85000 to 58000
- **THEN** the ledger contains the original posting, a reversal of it, and a new posting of 58000 linked to both
- **AND** the balance reflects 58000

### Requirement: Ledger totals derive from events
Every total or balance the system reports SHALL be computed from the posting and reversal events. Recomputing from the full event history SHALL give the same result.

#### Scenario: Rebuild from history
- **WHEN** the ledger's totals are recomputed from the event history
- **THEN** they equal the totals currently reported
