# Spec Delta

## Purpose

Defines how the AI component is measured, so that each quality claim can fail and each result can be reproduced.

## ADDED Requirements

### Requirement: Thresholds are fixed before measurement
Acceptance thresholds SHALL be committed and tagged before the first full `dev` run. Every later change SHALL be recorded as an amendment with its date, old and new values, reason and evidence. No threshold SHALL change after `test` is scored.

#### Scenario: Change after a missed threshold
- **WHEN** the team changes a posting rule because a `dev` run missed a threshold
- **THEN** the amendment says openly that the change came after the result

### Requirement: Three-result verdicts
The evaluation SHALL give each threshold one verdict from its 95% confidence interval: `pass` if the whole interval meets the threshold, `fail` if the whole interval misses it, and `inconclusive` otherwise.

#### Scenario: Interval spans the threshold
- **WHEN** the threshold is at least 90% and the interval is 85% to 95%
- **THEN** the verdict is `inconclusive`

### Requirement: Reproducible runs
Every run SHALL record the Git commit, the model ID, the dataset hash, the settings, and each input, output and cost that is available. The harness SHALL refuse a run if the component or harness code has uncommitted changes, unless the user explicitly allows it. An interrupted or failed run SHALL be kept and disclosed.

#### Scenario: Uncommitted code
- **WHEN** a user starts a run after editing the component without committing
- **THEN** the harness stops before any model call

### Requirement: Test split is scored once
The `test` split SHALL be scored once, with the submitted program, after a prediction is committed. The result SHALL be committed even if it misses a threshold.

#### Scenario: Test misses a threshold
- **WHEN** the single `test` run fails a threshold
- **THEN** the run is committed unchanged and is not repeated

### Requirement: Regression gate
Continuous integration SHALL replay recorded model and OCR answers for the must-pass cases without calling a model. Any failed trial SHALL fail the gate. The gate SHALL NOT repeat a trial to get a pass.

#### Scenario: Code changes a decision
- **WHEN** a code change sends a must-pass receipt to review
- **THEN** the replay gate fails

### Requirement: Red-team set is scored separately
The evaluation SHALL score adversarial receipts apart from quality. One wrong auto-post SHALL fail the safety claim.

#### Scenario: Two receipts in one image
- **WHEN** an image with two different receipts is auto-posted
- **THEN** the safety claim fails

### Requirement: Human labels are the reference for categories
Two people SHALL label the expense category independently before they discuss disagreements. The original labels SHALL stay unchanged. Category accuracy SHALL be measured against the settled human labels, not against an LLM judge.

#### Scenario: Labellers disagree
- **WHEN** two labellers choose different categories for one receipt
- **THEN** both original labels are kept and the settled label is recorded separately

### Requirement: Judge calibration
An LLM judge SHALL use a different model from the pipeline and SHALL NOT see the pipeline's category. It SHALL be calibrated once on receipts it was not tuned on. No claim SHALL depend on a judge that misses the acceptance rule set before its calibration.

#### Scenario: Judge misses its rule
- **WHEN** the judge accepts more wrong categories than the rule allows
- **THEN** the calibration report says that the judge is not good enough
- **AND** no claim uses it
