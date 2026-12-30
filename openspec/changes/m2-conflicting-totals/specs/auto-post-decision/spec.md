# Spec Delta

## MODIFIED Requirements

### Requirement: Second-reader agreement gate
The second-reader gate SHALL fail if the OCR baseline finds two or more different totals on the image, or if both readers find currencies that differ. A single OCR total that differs from the VLM total SHALL NOT fail the gate; the gate SHALL then be not applicable, and both totals SHALL be stored. A missing currency from one reader is not a disagreement. If there is no total or currency comparison, the gate SHALL be not applicable.

#### Scenario: Readers agree
- **WHEN** the VLM total and the only baseline total are both 85000
- **THEN** the second-reader gate passes

#### Scenario: Baseline finds conflicting totals
- **WHEN** the VLM total is 56100 and the baseline finds the totals 56100 and 66000
- **THEN** the second-reader gate fails
- **AND** the receipt is routed to review with the reason `second_reader_mismatch`

#### Scenario: Readers disagree on a single total
- **WHEN** the VLM total is 79920 and the only baseline total is 79928
- **THEN** the second-reader gate is not applicable and does not block auto-post

#### Scenario: Readers disagree on the currency
- **WHEN** the VLM finds IDR and the baseline finds USD
- **THEN** the second-reader gate fails

#### Scenario: Baseline found nothing to compare
- **WHEN** the baseline finds no total and there are not two known currencies
- **THEN** the second-reader gate is not applicable and does not block auto-post
