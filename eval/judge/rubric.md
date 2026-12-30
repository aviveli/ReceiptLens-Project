# Labelling rubric v1: expense category and auto-post vs. review

**Status:** v1, written before round 1. Aviv chose the rules by pointing to the team's specs and glossary. The agent wrote the text from those sources at Aviv's request. Aviv confirmed every anchored example against its image on 2026-12-30, and Gal confirmed them too.

Label each receipt from its image. The form also shows the model's extracted values; it hides the model's category and decision. Label alone, with no AI help and no discussion. If the rubric does not settle a case, choose the reading you think is right and write the reason in `notes`. Notes show which clauses need a fix in v2.

## 1. Decision: `auto_post` or `review`

**Question:** If the system posted the extracted values to the ledger without a person checking them, would the posting be correct?

Label `auto_post` only if **all** these conditions are true. Otherwise, label `review`.

| # | Condition | Source |
| --- | --- | --- |
| D1 | Every extracted amount matches the image: subtotal, tax, service charge, discount, total, and each line total. Amounts compare by value: `85.000` on the image is `85000`. | Glossary, *Auto-posting*: precision counts posted fields that "all match ground truth"; verifiability F3 |
| D2 | Each amount is in the correct field. For example, a printed tax that was extracted as a service charge is wrong, even when the total still adds up. | Receipt extraction spec; glossary, *Arithmetic Closure* (closure does not prove correctness) |
| D3 | The line items are the purchased items on the image, one entry per printed item line, with nothing missing and nothing added. Subtotal, tax, total, payment and change lines are not items. | Extraction signature instructions; glossary, *Line Item* |
| D4 | Each item name is the printed text. Capitalization and extra spaces do not matter. A different spelling, an abbreviation that is not on the image, or another item's name is wrong. | Harness scoring rule (`eval/harness/scoring.py`: case-folded, whitespace-collapsed), used for C1 and C5 |
| D5 | A field that is not printed is absent. A value that the model calculated or guessed is wrong, even if it is arithmetically correct. | Glossary, *Extraction*: "Fields not printed ... remain absent rather than being guessed" |
| D6 | Date and currency are either the printed values or absent. An unprinted currency is never inferred from the language or prices. A missing date does not cause `review`. | Auto-post decision spec, *Date does not affect auto-post*; glossary, *Extraction* |
| D7 | If a currency is printed, the total is at or below USD 200 at the configured rate (18,473 IDR per USD, so at most 3,694,600 IDR). | Auto-post decision spec, *User amount threshold gate* |

Do not label the system's gate mechanics. The label asks whether the values are safe to post. It does not ask what the gates would decide. For example, if a correct extraction passed arithmetic only after a retry, label it `auto_post`. The retry rule sends it to review, but that costs coverage, not precision.

If the image is too blurred, cut off or folded for you to check a value that the model extracted, label `review` and say so in `notes`.

## 2. Category

**Question:** Which category from list v2 does the receipt belong to?

Allowed values, in tie-break order: Food & Dining, Groceries, Transport, Shopping, Health, Entertainment, Bills & Utilities, Other, Bags, Fees, or `UNCATEGORIZED`.

| # | Rule | Source |
| --- | --- | --- |
| C1 | Give each purchased item a category, then add up the line totals per category. The receipt gets the category with the **largest spend**. | Expense categorization spec v2, *Item Category Map first*; glossary, *Expense Category* |
| C2 | If two categories have the same spend, choose the one earlier in the list order above. | Same spec, tie-break order |
| C3 | **Bags and Fees** (plastic bags, take-away charges and similar extra lines) never outweigh other items. Use Bags or Fees only if **every** item on the receipt is a bag or fee; then choose the one with the larger spend. | Category list v2 change: proposal, design and spec scenarios *A bag never outweighs other items* and *Only bags and fees* |
| C4 | Use **Other** when you can read the items and are sure that they fit none of the categories. | Glossary, *Expense Category*: "Other is a valid classification" |
| C5 | Use **`UNCATEGORIZED`** whenever you are unsure which category is correct, including when you cannot read the items. Write the reason in `notes`. | Team decision for rubric v1 (Aviv, 2026-12-30) |
| C6 | Classify by what the item is, not by the shop or the model's extracted name. If the model misread an item, use the item on the image. | The label is about the receipt; the model's extraction is judged in section 1 |

## 3. Anchored examples

These are real outputs from the [2026-12-29 USD 200 dev rerun](../runs/pipeline-dev-2026-12-29-usd200/results.md), taken from the drafting rows in [`README.md`](README.md). They are not in either labelling round. Aviv checked each anchor against its image on 2026-12-30, and Gal confirmed all five on the same day.

| Rule | Dev row | Label | Why |
| --- | ---: | --- | --- |
| D1-D7 all hold | 6 | `auto_post` | Three items; every amount and name matches the image. No currency is printed, and the currency is absent. |
| D6 (printed currency) | 17 | `auto_post` | One drink; the printed currency is extracted as `IDR`; the total, 20,000 IDR, is far below the cap. |
| D1 (wrong amount) | 5 | `review` | The image prints 8,000 for `LE MINERAL`, but the model extracted a line total of 6,000. |
| C1 (Food & Dining) | 62 | Food & Dining | French fries, a cheeseburger and Milo. |
| C3 (a bag never outweighs) | 89 | Food & Dining | A chocolate-chip bakery item plus `6001-Plastic Bag Small` at 0; the bag is ignored. |

## 4. Open questions for v2

Answer these from the round 1 disagreements, not before the round:

- Is bakery bread, for example row 31 `PREMIUM TOAST PAN BREAD`, **Groceries** or **Food & Dining**?
- Is a single snack or ready-to-eat food item **Groceries** or **Food & Dining**?
- How sure must a labeller be before using a category instead of `UNCATEGORIZED`?
- Are the printed contents of a package (row 67: `PAKET BER2` followed by unpriced lines) separate items under D3, or one item?
- If a discount makes the arithmetic close but you cannot find it on the image (row 55), is that a guessed value under D5?
