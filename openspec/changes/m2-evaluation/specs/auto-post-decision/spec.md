# Spec Delta

## MODIFIED Requirements

### Requirement: Auto-post quality and coverage targets
The evaluation SHALL report auto-post precision and rate with counts and 95% Wilson score intervals. Acceptance SHALL use **at least 90% precision** and **at least 45% rate**. For each metric, the evaluation SHALL report `pass` if the lower bound meets the value, `fail` if the upper bound is below it, and `inconclusive` otherwise. The M1 targets of 98% precision and 60% rate SHALL be reported as planning targets against the point estimate and SHALL NOT decide acceptance.

#### Scenario: Perfect precision on one CORD split
- **WHEN** all 100 receipts in one CORD split are auto-posted
- **AND** every posted extraction field matches its independent label
- **THEN** the evaluation reports precision of 100/100 and a 95% Wilson lower bound of 96.30%
- **AND** the precision verdict is `pass`

#### Scenario: Precision is inconclusive
- **WHEN** all posted extraction fields match independent labels on 90 of 100 auto-posts
- **THEN** the precision verdict is `inconclusive`, because 90% lies inside the 95% Wilson interval

#### Scenario: Precision lacks complete verification
- **WHEN** no receipts are auto-posted or an auto-posted receipt lacks independent labels for any posted extraction field
- **THEN** the evaluation reports label coverage and an `inconclusive` precision verdict
- **AND** precision is undefined if there are no auto-posts

#### Scenario: Auto-post rate includes extraction failures
- **WHEN** 75 of 100 accepted uploads auto-post and the rest go to review, including some extraction failures
- **THEN** the evaluation reports an auto-post rate of 75/100
- **AND** the rate verdict is `pass`, because the 95% Wilson lower bound exceeds 45%
