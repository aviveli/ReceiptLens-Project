# Spec Delta

## Purpose

Decides deterministically whether an extracted receipt is posted to the ledger automatically or sent to human review, so that every auto-posted number has passed checks that can be audited.

## ADDED Requirements

### Requirement: Auto-post only when every gate passes
The system SHALL auto-post only when arithmetic and completeness pass and no other applicable gate fails. Otherwise it SHALL route the receipt to review. The decision SHALL be deterministic and SHALL NOT use model confidence.

#### Scenario: All gates pass
- **WHEN** a receipt passes all applicable gates on its first extraction
- **THEN** it is auto-posted to the ledger

#### Scenario: One gate fails
- **WHEN** a receipt passes every gate except the amount threshold
- **THEN** it is routed to review
- **AND** it is not posted

#### Scenario: Same input, same decision
- **WHEN** the same extraction and the same user settings are evaluated twice
- **THEN** both evaluations produce the same decision and the same list of failed gates

### Requirement: Record the reasons for each decision
The system SHALL record every gate result and the final decision. It SHALL report each failed gate with its reason code: `arithmetic_failed`, `incomplete`, `amount_over_threshold`, or `second_reader_mismatch`. The legacy date gate SHALL be recorded as not applicable.

#### Scenario: Several failures listed
- **WHEN** a receipt fails both completeness and arithmetic
- **THEN** the review record lists both `incomplete` and `arithmetic_failed`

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
The completeness gate SHALL require a non-negative decimal total and at least one line item. Each item SHALL have a non-empty name and a line total. If the extraction has a currency, the currency SHALL be a valid ISO 4217 code. Currency, date, quantity, unit price, and merchant SHALL NOT be required.

#### Scenario: Missing total
- **WHEN** an extraction has a date and line items but no total
- **THEN** the completeness gate fails

#### Scenario: Currency not printed
- **WHEN** an extraction has a date, a total and line items, but the currency is absent because the receipt does not print it
- **THEN** the missing currency does not fail completeness

#### Scenario: No merchant
- **WHEN** an extraction has a date, a currency, a total and line items but no merchant
- **THEN** the completeness gate passes

#### Scenario: Line item without a line total
- **WHEN** an extraction has a date, a currency and a total, and its only line item has a name but no line total
- **THEN** the completeness gate fails

### Requirement: Date does not affect auto-post
The system SHALL NOT infer a missing receipt date. A missing date, a future date, or a date disagreement SHALL NOT block auto-post.

#### Scenario: Date is absent
- **WHEN** a receipt with no date passes every applicable gate
- **THEN** the receipt is auto-posted without a transaction date

### Requirement: User amount threshold gate
Each user SHALL have a USD auto-post amount threshold. If either reader finds a currency, the gate SHALL compare the total to the USD threshold using the configured conversion rate. For USD, the rate is 1. A detected currency without a configured rate SHALL route to review. If neither reader finds a currency, the amount gate SHALL be not applicable. The system SHALL NOT invent a currency.

#### Scenario: Below threshold
- **WHEN** the USD threshold is 200, the rate is 18,473 IDR per USD, and the total is 120,000 IDR
- **THEN** the amount gate passes

#### Scenario: User changes threshold
- **WHEN** a user lowers the threshold to USD 5 and uploads a receipt that totals USD 6
- **THEN** the amount gate fails

#### Scenario: Neither reader finds a currency
- **WHEN** neither reader finds a currency
- **THEN** the amount gate is not applicable

### Requirement: Second-reader agreement gate
The second-reader gate SHALL fail if the OCR total differs from the VLM total or if both readers find currencies that differ. A missing currency from one reader is not a disagreement. If there is no total or currency comparison, the gate SHALL be not applicable.

#### Scenario: Readers agree
- **WHEN** the VLM total and the baseline total are both 85000
- **THEN** the second-reader gate passes

#### Scenario: Readers disagree
- **WHEN** the VLM total is 85000 and the baseline total is 58000
- **THEN** the second-reader gate fails

#### Scenario: Baseline found nothing to compare
- **WHEN** the baseline finds no total and there are not two known currencies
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

### Requirement: Auto-post quality and coverage targets
The evaluation SHALL report auto-post precision and rate with counts and 95% Wilson score intervals. The M1 draft targets are **at least 98% precision** and **at least 60% rate**. For each metric, the evaluation SHALL report `pass` if the lower bound meets the target. It SHALL report `fail` if the upper bound is below the target and `inconclusive` otherwise. M2 SHALL freeze the targets before the first full `dev` run.

#### Scenario: Perfect precision on one CORD split is inconclusive
- **WHEN** all 100 receipts in one CORD split are auto-posted
- **AND** every posted extraction field matches its independent label
- **THEN** the evaluation reports precision of 100/100 and a 95% Wilson lower bound of 96.30%
- **AND** the precision verdict is `inconclusive`

#### Scenario: Precision is below target
- **WHEN** all posted extraction fields match independent labels on 90 of 100 auto-posts
- **AND** at least one posted extraction field differs from its label on each of the other 10
- **THEN** the evaluation reports precision of 90/100
- **AND** the precision verdict is `fail` because the 95% Wilson upper bound is below 98%

#### Scenario: Precision lacks complete verification
- **WHEN** no receipts are auto-posted or an auto-posted receipt lacks independent labels for any posted extraction field
- **THEN** the evaluation reports label coverage and an `inconclusive` precision verdict
- **AND** precision is undefined if there are no auto-posts

#### Scenario: Auto-post rate includes extraction failures
- **WHEN** 75 of 100 accepted uploads auto-post and the rest go to review, including some extraction failures
- **THEN** the evaluation reports an auto-post rate of 75/100
- **AND** the rate verdict is `pass` because the 95% Wilson lower bound exceeds 60%
