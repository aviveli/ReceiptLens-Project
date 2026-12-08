# Spec Delta

## Purpose

Decides deterministically whether an extracted receipt is posted to the ledger automatically or sent to human review, so that every auto-posted number has passed checks that can be audited.

## ADDED Requirements

### Requirement: Auto-post only when every gate passes
The system SHALL auto-post a receipt only when all gates pass: arithmetic closure, field completeness, no future date, amount within threshold, and second-reader agreement. Otherwise it SHALL route the receipt to review. The decision SHALL be deterministic and SHALL NOT use any model's self-reported confidence.

#### Scenario: All gates pass
- **WHEN** a receipt passes all five gates on its first extraction
- **THEN** it is auto-posted to the ledger

#### Scenario: One gate fails
- **WHEN** a receipt passes every gate except the amount threshold
- **THEN** it is routed to review
- **AND** it is not posted

#### Scenario: Same input, same decision
- **WHEN** the same extraction and the same user settings are evaluated twice
- **THEN** both evaluations produce the same decision and the same list of failed gates

### Requirement: Record the reasons for each decision
The system SHALL record, for every receipt, the result of each gate (pass, fail, or not applicable) and the final decision. A receipt routed to review SHALL list every gate that failed, each with its reason code: `arithmetic_failed` (arithmetic closure), `incomplete` (field completeness), `future_date` (no future date), `amount_over_threshold` (amount threshold) and `second_reader_mismatch` (second-reader agreement).

#### Scenario: Several failures listed
- **WHEN** a receipt fails both the completeness gate and the future-date gate
- **THEN** the review record lists both `incomplete` and `future_date` as reasons

### Requirement: Arithmetic closure gate
The arithmetic gate SHALL pass only if the line totals sum to the subtotal, and the subtotal plus tax plus service charge minus discount equals the total, each within the configured tolerance. Without a printed subtotal, the line-total sum takes its place. Absent tax, service charge and discount count as zero. A line item with both quantity and unit price SHALL have a line total equal to their product within the same tolerance.

#### Scenario: Receipt closes
- **WHEN** items sum to 80000, tax is 8000, service is 0 and the total is 88000
- **THEN** the arithmetic gate passes

#### Scenario: Receipt does not close
- **WHEN** items sum to 80000, tax is 8000 and the total is 85000
- **THEN** the arithmetic gate fails

#### Scenario: No subtotal printed
- **WHEN** a receipt has no subtotal, items sum to 80000, tax is 8000 and the total is 88000
- **THEN** the arithmetic gate passes

### Requirement: Field completeness gate
The completeness gate SHALL pass only if the extraction has a date, a currency, a total and at least one line item, all valid: the date is a real calendar date, the currency is an ISO 4217 code, the total is a decimal amount of zero or more, and every line item has a non-empty name and a line total. Quantity, unit price and merchant SHALL NOT be required fields.

#### Scenario: Missing total
- **WHEN** an extraction has a date and line items but no total
- **THEN** the completeness gate fails

#### Scenario: No merchant
- **WHEN** an extraction has a date, a currency, a total and line items but no merchant
- **THEN** the completeness gate passes

#### Scenario: Line item without a line total
- **WHEN** an extraction has a date, a currency and a total, and its only line item has a name but no line total
- **THEN** the completeness gate fails

### Requirement: No future date gate
The date gate SHALL fail only if the receipt's date is later than the upload date plus one day. A receipt of any age SHALL pass.

#### Scenario: Old receipt
- **WHEN** a receipt dated two years ago is uploaded today
- **THEN** the date gate passes

#### Scenario: Future date
- **WHEN** a receipt dated one week after the upload date is extracted
- **THEN** the date gate fails

### Requirement: User amount threshold gate
Each user SHALL have a base currency and an auto-post amount threshold, both initialized to the system defaults and editable by the user. The amount gate SHALL pass only if the receipt total is at or below the user's threshold and in the user's base currency.

#### Scenario: Below threshold
- **WHEN** a user's threshold is 500000 IDR and a receipt totals 120000 IDR
- **THEN** the amount gate passes

#### Scenario: User changes threshold
- **WHEN** a user lowers the threshold to 100000 IDR and then uploads a receipt totalling 120000 IDR
- **THEN** the amount gate fails

#### Scenario: Different currency
- **WHEN** a user's base currency is IDR and a receipt is in USD
- **THEN** the amount gate fails

### Requirement: Second-reader agreement gate
The second-reader gate SHALL fail if the OCR baseline found a total or date that differs from the VLM's value. If the baseline found neither value, the gate SHALL be marked not applicable and SHALL NOT block auto-post.

#### Scenario: Readers agree
- **WHEN** the VLM total and the baseline total are both 85000
- **THEN** the second-reader gate passes

#### Scenario: Readers disagree
- **WHEN** the VLM total is 85000 and the baseline total is 58000
- **THEN** the second-reader gate fails

#### Scenario: Baseline found nothing
- **WHEN** the baseline finds neither a total nor a date
- **THEN** the second-reader gate is not applicable and does not block auto-post

### Requirement: Retried results go to review until promoted
A receipt that passes the arithmetic gate only after one or more retries SHALL be routed to review, even if every other gate passes. This continues until retry results are promoted to auto-post (see the next requirement).

#### Scenario: Passed after retry, before promotion
- **WHEN** a receipt passes every gate but needed one retry, and retry results have not been promoted
- **THEN** it is routed to review with the reason `passed_after_retry`

### Requirement: Promote retry results based on measured acceptance
The system SHALL report how many retried results were reviewed and what share reviewers approved without edits. When that share reaches the promotion threshold (initially 90%) over at least the configured minimum number of reviewed retries, the system SHALL report that promotion is eligible. Retried results SHALL be auto-posted only after promotion is enabled in configuration.

#### Scenario: Threshold reached
- **WHEN** 200 retried results have been reviewed and 184 (92%) were approved unchanged
- **THEN** the retry acceptance report shows 92% and that promotion is eligible
- **AND** retried results still go to review until promotion is enabled in configuration

#### Scenario: Promotion enabled
- **WHEN** promotion is enabled in configuration and a retried result passes every gate
- **THEN** the receipt is auto-posted

#### Scenario: Below threshold
- **WHEN** 200 retried results have been reviewed and 170 (85%) were approved unchanged
- **THEN** the report shows promotion is not eligible
- **AND** retried results continue to go to review
