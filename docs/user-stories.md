# ReceiptLens user stories

These stories connect the M1 user goals to the capability requirements. Acceptance criteria link to the governing OpenSpec requirement; the spec remains authoritative when behavior changes.

## Uploader

**As a receipt owner, I want to submit a receipt image and check its processing status, so that I know whether it was posted or needs review.**

- **Given** a JPEG or PNG receipt, **when** I upload it, **then** the system stores the original image unchanged and returns a receipt ID with `pending`. [Accept receipt images](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md#requirement-accept-receipt-images)
- **Given** an accepted upload, **when** processing begins or ends, **then** I can read its current status and the system follows only the defined lifecycle transitions. [Receipt status lifecycle](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md#requirement-receipt-status-lifecycle)
- **Given** a printed date or currency is absent, **when** extraction completes, **then** the system leaves it absent rather than inferring it, and the completeness gate sends the receipt to review. [Structured extraction output](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md#requirement-structured-extraction-output), [Field completeness gate](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md#requirement-field-completeness-gate)
- **Given** a model call times out or a worker stops, **when** the configured attempt limit is reached, **then** the receipt remains visible for review with an explicit failure reason and message. [Processing failures](../openspec/changes/m1-receipt-ledger-requirements/specs/receipt-extraction/spec.md#requirement-processing-failures), [Queue receipts that need review](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md#requirement-queue-receipts-that-need-review)

## Reviewer

**As a reviewer, I want to see the receipt image, extracted fields, independent-reader values and all routing reasons, so that I can approve, correct or reject a receipt with evidence.**

- **Given** a receipt in review, **when** I open it, **then** I see the original image, available extracted values, second-reader values and every reason for review. [Queue receipts that need review](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md#requirement-queue-receipts-that-need-review), [Record the reasons for each decision](../openspec/changes/m1-receipt-ledger-requirements/specs/auto-post-decision/spec.md#requirement-record-the-reasons-for-each-decision)
- **Given** a receipt that needed an arithmetic retry, **when** I review it, **then** I can compare the first and final extractions and the final one is marked as a suggestion. [Show retry results as suggestions](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md#requirement-show-retry-results-as-suggestions)
- **Given** a receipt in review, **when** I approve it unchanged, edit and approve it, or reject it, **then** the system records the corresponding outcome and resolves it at most once. [Approve, edit or reject](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md#requirement-approve-edit-or-reject)
- **Given** the values I am about to approve fail arithmetic closure, **when** I submit the approval, **then** the system shows the violated constraint and requires explicit acknowledgement before posting. [Approval despite an arithmetic failure requires acknowledgement](../openspec/changes/m1-receipt-ledger-requirements/specs/review-queue/spec.md#requirement-approval-despite-an-arithmetic-failure-requires-acknowledgement)

## Auditor

**As an auditor, I want to trace ledger entries to their receipt and decision evidence and export a month's active postings, so that I can verify reported expenses and corrections.**

- **Given** a ledger posting, **when** I inspect it, **then** I can see the receipt image, posted values, decision source, reviewer when applicable, five gate results, retry count, category and category source. [Posting provenance](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md#requirement-posting-provenance)
- **Given** a posting has been corrected, **when** I inspect the ledger, **then** the original remains immutable and the reversal and any replacement posting are linked. [Reversal and correction](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md#requirement-reversal-and-correction)
- **Given** a calendar month, **when** I request its ledger list or CSV, **then** both contain the same active postings and event-derived totals; reversed postings are excluded. [Ledger query and export](../openspec/changes/m1-receipt-ledger-requirements/specs/expense-ledger/spec.md#requirement-ledger-query-and-export)
