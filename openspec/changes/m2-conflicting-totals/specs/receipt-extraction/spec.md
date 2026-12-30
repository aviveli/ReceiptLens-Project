# Spec Delta

## MODIFIED Requirements

### Requirement: Independent second reader
For every receipt, the system SHALL also read the total and date using the non-AI OCR baseline, independently of the VLM, and store the result next to the VLM extraction. If the baseline finds two or more different totals, it SHALL NOT choose one; it SHALL store all of them as conflicting totals.

#### Scenario: Second reader result stored
- **WHEN** a receipt is extracted
- **THEN** the stored record contains the baseline's total and date, or marks each as not found

#### Scenario: Conflicting totals stored
- **WHEN** the baseline finds the totals 56100 and 66000 on one image
- **THEN** the stored record contains both as conflicting totals and marks the total as not found
