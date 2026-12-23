# Spec Delta

## Purpose

Gives a human the information to approve, correct or reject every receipt the system will not post on its own, and records each outcome so that review quality can be measured.

## ADDED Requirements

### Requirement: Queue receipts that need review
The system SHALL place every receipt that is not auto-posted in a review queue and list it until a reviewer resolves it. Each queue entry SHALL show the original image, the extracted fields, the second reader's values, and the reasons it was routed to review.

#### Scenario: Receipt enters the queue
- **WHEN** a receipt is routed to review with the reason `amount_over_threshold`
- **THEN** it appears in the review queue with its image, extracted fields, baseline values and that reason

#### Scenario: Extraction failed
- **WHEN** a receipt is routed to review with the reason `extraction_failed`
- **THEN** the queue entry shows the image and the stored error message
- **AND** the reviewer can enter the fields and approve, or reject the receipt

### Requirement: Approve, edit or reject
A reviewer SHALL be able to approve a receipt as extracted, edit any extracted field and then approve, or reject it. Approving SHALL post the receipt to the ledger with the approved values. Rejecting SHALL remove it from the queue without posting. A receipt SHALL be resolved at most once.

#### Scenario: Approve unchanged
- **WHEN** a reviewer approves a receipt without editing
- **THEN** it is posted with the extracted values and recorded as `approved_unchanged`

#### Scenario: Edit then approve
- **WHEN** a reviewer changes the total from 58000 to 85000 and approves
- **THEN** it is posted with total 85000 and recorded as `approved_edited`, together with the original and new value of each changed field

#### Scenario: Reject
- **WHEN** a reviewer rejects a receipt
- **THEN** nothing is posted and the receipt is recorded as `rejected`

### Requirement: Approval despite an arithmetic failure requires acknowledgement
When the values a reviewer is about to approve fail the arithmetic closure gate, whether unchanged or edited, the system SHALL show which constraint is violated. The system SHALL post such a receipt only after the reviewer explicitly acknowledges the failure, and the posting SHALL be marked `arithmetic_override`. Without the acknowledgement, approval SHALL be blocked.

#### Scenario: Approve unchanged despite arithmetic failure
- **WHEN** the extracted items sum to 80000, the total reads 72000 because a printed discount was not extracted, and the reviewer approves without editing
- **THEN** the violated constraint is shown and the reviewer is asked to acknowledge it
- **AND** after the acknowledgement the receipt is posted as `approved_unchanged` and marked `arithmetic_override`

#### Scenario: Edit leaves receipt inconsistent
- **WHEN** a reviewer edits the total to a value that does not match the subtotal, tax and service charge, and does not acknowledge the failure
- **THEN** approval is blocked and the violated constraint is shown

#### Scenario: Edited values close
- **WHEN** a reviewer adds the missing discount so the arithmetic gate passes, and approves
- **THEN** the receipt is posted as `approved_edited` without `arithmetic_override` and without an acknowledgement step

### Requirement: Show retry results as suggestions
For a receipt that needed retries, the queue entry SHALL show the first extraction and the final retried extraction side by side, and SHALL mark the retried one as a suggestion.

#### Scenario: Receipt with a retry
- **WHEN** a receipt routed with `passed_after_retry` is opened
- **THEN** the reviewer sees the first and the retried extraction, with the changed fields highlighted
