# Team-labelled dimension: expense category and auto-post vs. review

CORD has no labels for the expense category or for whether a receipt should be auto-posted. Two team members label these from a written rubric. Cohen's κ shows whether the rubric is clear enough for the labels to be used as ground truth for C9 and for calibrating the judge.

## Order

The commit history must show this order:

1. **Rubric v1:** write `rubric.md` from the 20 drafting outputs, then commit it.
2. **Round 1 (blind):** each labeller labels the same 30 receipts alone, with no AI help and no discussion. Commit `labels/round1/<name>.csv`.
3. **κ on round 1:** run the commands below and record the results and disagreements in `agreement.md`.
4. **Rubric v2:** for each disagreement, find the clause that allowed both readings, fix it, then commit `rubric.md` again.
5. **Round 2:** label the remaining 50 receipts, commit `labels/round2/<name>.csv`, then compute κ again.
6. **Decision recheck:** repeat the decision on 40 random receipts and commit `labels/recheck/<name>.csv`. Only Gal did this; Ido agreed with the result. See [why](agreement.md#the-decision-labels-are-not-usable).
7. **Judge:** build and calibrate the judge only after step 6.

## Receipts

`make_forms.py` draws the samples from the 100 dev receipts with seed `20261230`. Round 1 excludes the 33 receipts that a team member already studied in the mismatch review.

| Set | Dev rows |
| --- | --- |
| Rubric drafting (20) | 3, 4, 5, 6, 17, 19, 25, 31, 46, 48, 53, 55, 62, 67, 71, 89, 91, 96, 98, 99 |
| Round 1, blind (30) | 8, 14, 15, 16, 18, 20, 24, 26, 28, 33, 36, 40, 43, 44, 52, 54, 60, 64, 68, 72, 73, 74, 78, 79, 81, 82, 87, 93, 94, 97 |
| Round 2 (50) | All other dev rows |

The drafting receipts are labelled after rubric v2, so the team labels all 100 dev receipts in total.

## Forms

The forms embed receipt images, so never commit them. Build them on a computer that has `data/images/`:

```powershell
python -m eval.judge.make_forms draft  data/images/receiptlens-rubric-draft-outputs.html
python -m eval.judge.make_forms round1 data/images/receiptlens-labels-round1.html
python -m eval.judge.make_forms round2 data/images/receiptlens-labels-round2.html
python -m eval.judge.make_forms draft-labels data/images/receiptlens-labels-drafting.html
python -m eval.judge.make_forms recheck data/images/receiptlens-decision-recheck.html
```

The drafting form shows the model's category, decision and gate results. The labelling forms hide them to avoid anchoring, but show the image and the model's extracted values. **Download CSV** writes the format below.

```csv
# labeller: Aviv, date: 2026-12-30, round: round1
row,category,decision,notes
8,Food & Dining,auto_post,
```

`category` is one of category list v2 or `UNCATEGORIZED`. `decision` is `auto_post` or `review`.

## Agreement

```powershell
python -m eval.harness kappa eval/judge/labels/round1/<a>.csv eval/judge/labels/round1/<b>.csv --column category
python -m eval.harness kappa eval/judge/labels/round1/<a>.csv eval/judge/labels/round1/<b>.csv --column decision
```
