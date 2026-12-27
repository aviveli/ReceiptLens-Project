# Spec Delta

## MODIFIED Requirements

### Requirement: Validate extraction output at the model boundary
The system SHALL validate every VLM response against the extraction schema before any downstream use. A response that fails validation SHALL get one format repair for each processing attempt: one more VLM call with the image and the validation errors. A format repair SHALL NOT count as an arithmetic retry. If the repair also fails validation, the extraction SHALL be treated as an extraction failure, and the content of neither response SHALL be posted.

#### Scenario: Malformed model output repaired
- **WHEN** the VLM returns a response containing a non-numeric amount and the format repair returns a valid extraction
- **THEN** the gates evaluate the repaired extraction
- **AND** `retry_count` is 0

#### Scenario: Malformed model output
- **WHEN** the VLM returns a response missing the required structure and the format repair also fails validation
- **THEN** the extraction is marked as failed validation
- **AND** the receipt is routed to review with the reason `validation_failed`
