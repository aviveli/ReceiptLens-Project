# Agreement report: round 1 (DRAFT)

**Status:** draft. The agent computed the numbers and prepared the tables. Every `TEAM:` field is for the labellers to fill in together. The round 1 labels stay as submitted.

Labellers: Gal and Ido, 2026-12-30, [rubric v1](rubric.md), the 30 round 1 receipts in the [README](README.md#receipts).

## Result

| Dimension | Same label | Cohen's κ |
| --- | ---: | ---: |
| Category | 24/30 (80.0%) | 0.171 |
| Decision | 29/30 (96.7%) | 0.000 |

Reproduce from the [label files](labels/round1/):

```powershell
python -m eval.harness kappa eval/judge/labels/round1/gal.csv eval/judge/labels/round1/ido.csv --column category
python -m eval.harness kappa eval/judge/labels/round1/gal.csv eval/judge/labels/round1/ido.csv --column decision
```

**Why κ is low while raw agreement is high.** The labels are very uneven, so κ expects a lot of agreement by chance. Both labellers chose Food & Dining on 23 of the 30 receipts. For the decision, Gal used `auto_post` on all 30 and Ido on 29. When one labeller uses a single label, observed and expected agreement are equal and κ is 0. This round therefore says little about whether the two would agree on receipts that need `review`.

**TEAM: what does this κ say about how you each use the terms?**

## Disagreements

| Row | Extracted items | Gal | Ido | Rubric clause that allowed both readings | Settled label | Change in v2 |
| ---: | --- | --- | --- | --- | --- | --- |
| 20 | JAMUR; TAHU | Food & Dining | Groceries | C1 and C6 do not say when an ingredient counts as a prepared dish | Food & Dining | C7, C9 |
| 36 | Soft Ori 3 Top | Food & Dining | Shopping | C6: the item name does not say what it is | Food & Dining | C7 |
| 43 | ROTI UNYIL (170); PAPER BAG BESAR | Groceries | Food & Dining | No rule for bread (v1 open question) | Groceries | C8 |
| 54 | 4003-Blueberry Fuji; 6001-Plastic Bag Small | Food & Dining | Groceries | C6: the name can be read as fruit or as a bakery item | Food & Dining | C7 |
| 64 | WHOLE WHEAT PAN BREAD | Groceries | Food & Dining | No rule for bread (v1 open question) | Groceries | C8 |
| 68 | Honey Mandarin | Groceries | Food & Dining | No rule for fresh fruit | Groceries | C8 |
| 16 | no item name; line total 20,000 | `auto_post` | `review` ("not enough data -badreciept") | D4 against the unreadable-image clause | `auto_post` | D4 |

**How these were settled:** by adopting Gal's label on every row, at Gal's request on 2026-12-30. Ido then agreed to the result, as reported by Gal. The agent proposed the rubric clauses and the v2 rules that follow from those labels.

Five of the six category disagreements are between Food & Dining and Groceries.

## Agreed labels to check

κ cannot show a rule that both labellers read the same way but the rubric reads differently. After the round, the agent compared five images with the extraction (rows 8, 16, 36, 93 and 94; the other 25 were not checked). Both labellers chose `auto_post` on these three:

| Row | Difference between image and extraction | Clause to discuss | Settled |
| ---: | --- | --- | --- |
| 36 | Three printed topping lines priced 0 are not in the extraction | D3 | `auto_post`; v2 D3 allows it |
| 93 | Printed "THUOSAND" (as the agent reads it), extracted "THOUSAND" | D4 | `auto_post`; v2 D4 allows it |
| 94 | Printed "Fettucine", extracted "Fettuccine"; printed "OTHERS 7.280" extracted as tax | D4, D2 | `auto_post`; v2 D4 and D2 allow it |

## Effect on the contract

[C9](../contract.yaml) says its Must is amended openly if the labellers agree on fewer than about 80% of items. Round 1 is at 80.0% (95% Wilson CI: 62.7% to 90.5%). **TEAM: decide after round 2.**

## Round 2

Not started. [Rubric v2](rubric.md) is agreed; both labellers now label alone.
