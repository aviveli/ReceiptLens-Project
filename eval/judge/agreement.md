# Agreement report (DRAFT)

**Status:** draft. The agent computed the numbers and prepared the tables. Every `TEAM:` field is for the labellers to fill in together. The round 1 labels stay as submitted.

Labellers: Gal and Ido, 2026-12-30, [rubric v1](rubric.md), the 30 round 1 receipts in the [README](README.md#receipts).

## Round 1 result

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

**What it says about the terms.** The labellers did not share a boundary between Food & Dining and Groceries: five of the six disagreements are there. Neither labeller always chose the broader term. Gal chose Groceries for bread and fruit (rows 43, 64 and 68), and Ido chose it for rows 20 and 54. Rubric v1 had no rule for bread or fresh fruit, so v2 added C7 to C9.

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

[C9](../contract.yaml) says its Must is amended openly if the labellers agree on fewer than about 80% of items. Round 1 is at 80.0% (95% Wilson CI: 62.7% to 90.5%). After rubric v2 it is 61/70 (87.1%; 77.3% to 93.1%), so the condition for an amendment is not met.

## Round 2

Both labellers used [rubric v2](rubric.md). The files are kept as submitted.

| Set | Category, same label | Category κ | Decision, same label | Decision κ |
| --- | ---: | ---: | ---: | ---: |
| [Round 2](labels/round2/) (50) | 44/50 (88.0%) | 0.452 | 50/50 | undefined |
| [Drafting receipts](labels/drafting/) (20) | 17/20 (85.0%) | 0.333 | 20/20 | undefined |
| All 100, with round 1 | 85/100 (85.0%) | 0.338 | 99/100 | 0.000 |

The drafting set is not a clean test: rows 5, 6, 17, 62 and 89 are answered in the rubric, and some of its receipts were in the mismatch review.

### Category disagreements, settled

| Row | Gal | Ido | Settled label |
| ---: | --- | --- | --- |
| 17 | Groceries | Food & Dining | Groceries |
| 22 | Groceries | Food & Dining | Groceries |
| 23 | Food & Dining | Groceries | Food & Dining |
| 29 | Health | Food & Dining | Health |
| 32 | Food & Dining | Groceries | Food & Dining |
| 38 | UNCATEGORIZED | Food & Dining | UNCATEGORIZED |
| 84 | Food & Dining | Groceries | Food & Dining |
| 89 | Food & Dining | Groceries | Food & Dining |
| 98 | Shopping | Food & Dining | Shopping |

Settled on 2026-12-30 by adopting Gal's label on every row. Gal reports that Ido approved.

Two settled labels do not follow rubric v2 as written: C7 puts drinks and desserts under Food & Dining, but row 17 (a lemonade) and row 22 (`RedVelvet Nutella`) are settled as Groceries. The team kept both labels: Gal decided to use Gal's answers on all nine rows, and Ido approved. No reason for these two rows was recorded, so they are known exceptions to C7. The rubric was not changed before the judge was calibrated.

### The decision labels are not usable

Both labellers chose `auto_post` on all 70 receipts, so κ is undefined. The labels also conflict with evidence the team had already recorded:

- Row 5 is the rubric's own anchor for `review`, but both labelled it `auto_post`.
- In the [mismatch review](../../improvement-log.md#2026-12-30---team-triage-of-the-amount-mismatches), Gal and Aviv found the model wrong on rows 4, 47, 48, 69 and 92. Both labellers chose `auto_post` on all five.

The perfect agreement therefore does not show that the postings were correct.

**Why this happened.** In Gal's words: "we agreed that nothing was wrong. but then we changed it, and we both agree on what should and shouldnt be auto-post." In the first labelling, both labellers judged that every one of these receipts could be posted. The recheck below asked directly whether the model copied the receipt correctly, and its result is the team's final view.

### Decision recheck

The plan was that each labeller repeats the decision alone on 40 receipts. Only Gal did so, with a form that states the question directly: did the model copy this receipt correctly? The receipts were drawn at random from all 100 (seed 20261231) without looking at the labels. This is a second pass, not a blind round: the labellers have seen these receipts, and rows 16, 47, 69, 92 and 93 were discussed after labelling. The original labels stay in the repository.

**Result:** [Gal's recheck](labels/recheck/gal.csv) has 38 `auto_post` and 2 `review`. Gal reports that Ido agreed with these decisions. They are one agreed set, not two independent sets, so no κ can be calculated.

| Row | Why `review` |
| ---: | --- |
| 69 | The model calculated the tax instead of reading 15.908 |
| 92 | The model swapped the tax and the service charge |

**Limits:**

- With only two `review` labels, the set cannot show how well a judge finds wrong postings.
- Row 47 was marked wrong in the mismatch review but `auto_post` here. Gal confirmed `auto_post` on 2026-12-30: the receipt prints 42,000 next to `ITEMS :1`, without the word subtotal, so an empty subtotal is correct. Row 4 has the same layout (41,000), so Gal applied the same rule to it.
