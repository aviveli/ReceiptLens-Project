# Spec Delta

## MODIFIED Requirements

### Requirement: Arithmetic retry with the violated constraint
The system SHALL support a configured maximum number of arithmetic retries, which defaults to **0**. When an extraction fails the arithmetic check and the maximum is not reached, the system SHALL re-prompt the VLM with the image and a statement of the violated constraint. The system SHALL record the number of retries used and the tokens consumed for every receipt.

#### Scenario: Default configuration
- **WHEN** the first extraction fails the arithmetic check and the maximum is 0
- **THEN** no retry is made
- **AND** the receipt is routed to review with the reason `arithmetic_failed`

#### Scenario: Retry succeeds
- **WHEN** the maximum is at least 1, and the first extraction's line items sum to 80000 but the total is 85000
- **THEN** the VLM is re-prompted with a statement that the items sum to 80000 and the total reads 85000
- **AND** if the new extraction closes, the receipt continues with `retry_count` = 1 recorded

#### Scenario: Retry budget exhausted
- **WHEN** the extraction still fails the arithmetic check after the maximum number of retries
- **THEN** no further retries are made
- **AND** the receipt is routed to review with the last extraction and the reason `arithmetic_failed`
