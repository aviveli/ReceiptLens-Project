# Judge calibration: expense category

**Status:** run once on 2026-12-30. The agent recorded the measurements. The team has not changed any label since.

**Verdict:** the [category judge](judge.py) is **not good enough** to replace human labels. It met one of the two conditions set [before the run](../../docs/journal.md#2026-12-30---prediction-for-the-judge-calibration).

| Condition | Result | Met? |
| --- | --- | --- |
| Agrees with the settled labels at least as often as Gal and Ido agreed on the same receipts (44/50) | 44/50 | Yes |
| Accepts at most a quarter of the wrong pipeline categories | 2/7 (28.6%) | No |

## Method

- **Judge:** `gpt-5.4-mini-2026-03-17`. It sees the image and the category rules, never the pipeline's category. Code compares the two afterwards. See [ADR-0010](../../docs/adr/0010-judge-design.md).
- **Practice set:** the 50 drafting and round 1 receipts. The judge was run once on them and not changed.
- **Calibration set:** the 50 round 2 receipts. None of them is an example in the rubric.
- **Reference:** the settled human labels. Gal and Ido labelled alone; their disagreements were settled with Gal's labels.
- **Judged run:** [`pipeline-dev-2026-12-30-new-rules`](../runs/pipeline-dev-2026-12-30-new-rules/metrics.json).

## Results

| Measure | [Practice](results/tune-2026-12-30-1.json) (50) | [Calibration](results/calibrate-2026-12-30-1.json) (50) | 95% CI (calibration) |
| --- | ---: | ---: | --- |
| Same category as people | 44/50 | 44/50 (88.0%) | 76.2% to 94.4% |
| Cohen's κ | 0.574 | 0.415 | not computed |
| Right pipeline category rejected | 3/38 | 3/43 (7.0%) | 2.4% to 18.6% |
| Wrong pipeline category accepted | 3/12 | 2/7 (28.6%) | 8.2% to 64.1% |
| Cost | USD 0.107 | USD 0.112 | |

Errors per class on the calibration set:

| Human label | Receipts | Missed by the judge |
| --- | ---: | ---: |
| Food & Dining | 44 | 1 |
| Groceries | 3 | 3 |
| UNCATEGORIZED | 2 | 1 |
| Health | 1 | 1 |

### Disagreements

| Row | Human | Judge | Pipeline |
| ---: | --- | --- | --- |
| 22 | Groceries | Food & Dining | Food & Dining |
| 29 | Health | Other | Shopping |
| 51 | Food & Dining | Groceries | Food & Dining |
| 66 | Groceries | UNCATEGORIZED | Groceries |
| 83 | Groceries | Food & Dining | Food & Dining |
| 90 | UNCATEGORIZED | Entertainment | UNCATEGORIZED |

On some rows the human label may be the one that does not follow the rubric. Row 22 (`RedVelvet Nutella`) and row 83 (`S-Milk tea 100%`) are labelled Groceries, but C7 puts desserts and drinks under Food & Dining. Those two rows are also the two wrong acceptances. The labels were not changed after the run.

**Was the judge right on any of them?** The team kept its own label on all six rows, so all six count against the judge. Under C7 as written, the judge would be right on rows 22 and 83. It would then agree on 46 of 50 receipts and accept 0 of 5 wrong categories. This does not change the verdict, because the labels were fixed before the run and are not changed to fit it.

## Use

- **No claim depends on this judge.** C9 uses the human labels.
- **Wrong instrument for:** receipts that are not Food & Dining (it missed 5 of 6), and the `auto_post` or `review` decision, for which only 2 `review` labels exist.
- **Limits:** seven wrong categories are too few for a firm error rate, and 44 of the 50 receipts are Food & Dining. The judge and the pipeline come from the same provider, so they can share mistakes.
