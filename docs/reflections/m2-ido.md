# Milestone 2 reflection: Ido

## 1. What I owned and reviewed

According to the [M2 ownership record](../m2-ownership.md), I owned:

- The [specification](../../openspec/changes/), including the [M2 evaluation change](../../openspec/changes/m2-evaluation/proposal.md).
- The [glossary](../glossary.md), handed over to me by Aviv, and [verifiability](../verifiability.md), handed over by Gal.
- The [labelling rubric](../../eval/judge/rubric.md), the [human labels](../../eval/judge/labels/), the [agreement report](../../eval/judge/agreement.md), and the [category judge](../../eval/judge/judge.py) with its [calibration](../../eval/judge/calibration.md).

I reviewed the [decomposition](../m2-decomposition.md), [component tests](../../services/ai/tests/), [baseline](../../services/ai/ocr.py), [harness](../../eval/harness/), [regression](../../eval/sets/regression/) and [red-team](../../eval/sets/redteam/README.md) sets, [runs](../../eval/runs/), [hook experiment](../m2-hook-experiment.md), [journal](../journal.md), and [ownership record](../m2-ownership.md). The [M2 index](../m2-index.md) lists each reviewer.

## 2. Self-placement

These are the highest Bloom levels I can demonstrate without looking at the documents:

| Topic | Level | Evidence |
| --- | ---: | --- |
| AI component | 4 | Aviv and I decided the [second-reader approach](../adr/0004-second-reader-as-auto-post-signal.md). I can analyze why it changed: Tesseract misread 79.920 as 79.928 on RG05, so a single different OCR total no longer blocks. Only conflicting totals block ([ADR-0009](../adr/0009-second-reader-blocks-on-conflicting-totals.md)). |
| Prompt program | 4 | Aviv and I wrote the [first DSPy signatures](../m2-first-versions.md#first-versions) before the AI critique (commit `90c8d17`). I can analyze what the critique showed was missing, such as untyped `str` outputs and no rule for thousands separators like `85.000`. |
| Evaluation | 3 | I can apply the harness to compute agreement from the label files, for example `python -m eval.harness kappa eval/judge/labels/round1/gal.csv eval/judge/labels/round1/ido.csv --column category`. |
| Judge and agreement | 2 | I can explain why [round 1](../../eval/judge/agreement.md#round-1-result) had 24 of 30 matching category labels (80%) but κ of only 0.171: both of us chose Food & Dining on 23 of 30 receipts, so most of that agreement could happen by chance. |

## 3. A decision: where Food & Dining ends and Groceries begins

In [round 1](../../eval/judge/agreement.md#disagreements), five of the six category disagreements between Gal and me were Food & Dining against Groceries. Rubric v1 had no rule for bread or fresh fruit.

The team settled these disagreements with Gal's labels. From those labels, the agent drafted three rubric v2 rules, which I agreed to before round 2 (commit `89c9617`):

- **C7:** prepared or ready-to-eat food, drinks and desserts are Food & Dining.
- **C8:** food bought to use later, such as loaves, bulk bread, whole fruit and raw ingredients, is Groceries.
- **C9:** if an item fits both, restaurant signs such as tax or service lines mean Food & Dining. Otherwise, choose Food & Dining.

The second-best option was to classify by shop type. For example, rice from a restaurant would be Food & Dining, and rice from a supermarket would be Groceries. That option would win if merchant names were visible. In CORD, they are masked, so we had to classify by the item itself.

## 4. An expectation I got wrong

**Prediction:** I expected the receipts to be spread across many categories. I did not write this in the journal before labelling, so there is no dated prediction entry.

**Observation:** most receipts were from restaurants and cafés. In round 1, Gal and I both chose Food & Dining on 23 of 30 receipts. Across all 100 `dev` receipts, [87 settled labels are Food & Dining](../m2-eval-report.md#2-results-against-the-contract).

**Belief revised:** the hard part of category labelling on CORD is not choosing among many categories. It is one boundary: Food & Dining against Groceries. The skew also explains low κ despite high raw agreement, and why a rule that always answers Food & Dining would get 87 of 100 right.

**Artifact changed:** [rubric v2](../../eval/judge/rubric.md) added C7–C9 for that boundary. In [round 2](../../eval/judge/agreement.md#round-2), category agreement rose to 44 of 50 (88%), with κ of 0.452.

## 5. How we used and checked AI

We used AI to build the [labelling forms](../../eval/judge/make_forms.py). Each form is an HTML page that shows the receipt image next to the extracted values, records our labels, and exports them as CSV. The forms hide the model's category and decision, so they could not influence our labels. We labelled every receipt by hand: 30 blind in round 1, then 70 with rubric v2.

We checked the output by comparing the two independent label files. That showed a failure: both labellers marked every round 2 and drafting receipt `auto_post`, including receipts with known model errors. The [decision labels were therefore unusable](../../eval/judge/agreement.md#the-decision-labels-are-not-usable), and Gal ran a [decision recheck](../../eval/judge/agreement.md#decision-recheck) on 40 random receipts, which found 2 that needed review.

Measured across iterations, category agreement improved from 24 of 30 (κ 0.171) with rubric v1 to 44 of 50 (κ 0.452) with v2. The [judge calibration](../../eval/judge/calibration.md) then showed that the AI judge was not good enough to replace our labels: it accepted 2 of 7 wrong pipeline categories.

## 6. My M1 commitment

I did not fully do what I committed to. I should have inspected the receipts before labelling, so I would know which category conflicts to expect. I did not do that at the beginning. Round 1 showed the cost: [five of six category disagreements](../../eval/judge/agreement.md#disagreements) were on the Food & Dining against Groceries boundary, which rubric v1 did not cover.

## 7. My M3 commitment

**Inspect a sample first.** Before I write labelling rules or start labelling, I will review 20 random items and write down the categories and borderline cases I expect. I will then compare the actual disagreements with that list.
