# Labelling rubric v2: expense category and auto-post vs. review

**Status:** v2, 2026-12-30, agreed by Gal and Ido (Ido's agreement reported by Gal). Written after the [round 1 agreement report](agreement.md). The seven disagreements were settled by adopting Gal's labels, at Gal's request. The agent wrote the rules from those labels, the labels both labellers gave, and the team's Item Category Map. Text marked **(v2)** is new. v1 is in the Git history (`b7972d2`).

Label each receipt from its image. The form also shows the model's extracted values; it hides the model's category and decision. Label alone, with no AI help and no discussion. If the rubric does not settle a case, choose the reading you think is right and write the reason in `notes`. Notes show which clauses need a fix in v2.

## 1. Decision: `auto_post` or `review`

**Question:** If the system posted the extracted values to the ledger without a person checking them, would the posting be correct?

Label `auto_post` only if **all** these conditions are true. Otherwise, label `review`.

| # | Condition | Source |
| --- | --- | --- |
| D1 | Every extracted amount matches the image: subtotal, tax, service charge, discount, total, and each line total. Amounts compare by value: `85.000` on the image is `85000`. | Glossary, *Auto-posting*: precision counts posted fields that "all match ground truth"; verifiability F3 |
| D2 | Each amount is in the correct field. For example, a printed tax that was extracted as a service charge is wrong, even when the total still adds up. **(v2)** Exception: a printed charge that is neither tax nor service, such as `OTHERS`, may be in the tax field if its amount is right, because the contract has no field for it. | Receipt extraction spec; glossary, *Arithmetic Closure* (closure does not prove correctness) |
| D3 | The line items are the purchased items on the image, one entry per printed item line, with nothing missing and nothing added. Subtotal, tax, total, payment and change lines are not items. **(v2)** Free options printed under an item at price 0, such as toppings, may be missing. | Extraction signature instructions; glossary, *Line Item* |
| D4 | Each item name is the printed text. Capitalization and extra spaces do not matter. A different spelling, an abbreviation that is not on the image, or another item's name is wrong. **(v2)** Exception: a spelling difference of one or two letters is acceptable if the item is still clearly the same, such as `Fettucine` and `Fettuccine`. If no item name is visible on the image, an absent name is correct. | Harness scoring rule (`eval/harness/scoring.py`: case-folded, whitespace-collapsed), used for C1 and C5 |
| D5 | A field that is not printed is absent. A value that the model calculated or guessed is wrong, even if it is arithmetically correct. | Glossary, *Extraction*: "Fields not printed ... remain absent rather than being guessed" |
| D6 | Date and currency are either the printed values or absent. An unprinted currency is never inferred from the language or prices. A missing date does not cause `review`. | Auto-post decision spec, *Date does not affect auto-post*; glossary, *Extraction* |
| D7 | If a currency is printed, the total is at or below USD 200 at the configured rate (18,473 IDR per USD, so at most 3,694,600 IDR). | Auto-post decision spec, *User amount threshold gate* |

Do not label the system's gate mechanics. The label asks whether the values are safe to post. It does not ask what the gates would decide. For example, if a correct extraction passed arithmetic only after a retry, label it `auto_post`. The retry rule sends it to review, but that costs coverage, not precision.

If the image is too blurred, cut off or folded for you to check a value that the model extracted, label `review` and say so in `notes`. **(v2)** This does not apply to an item name that the image does not show; see D4.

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
| C7 **(v2)** | **Prepared or ready-to-eat food is Food & Dining:** dishes, drinks, desserts, and single filled or sweet bakery items such as buns, donuts and pastries. | Gal's labels for rows 20, 36 and 54; [Item Category Map](../config/item-category-map.csv): `1001 choco bun`, `redbean bread`, `twist donut` |
| C8 **(v2)** | **Food to take home and use later is Groceries:** loaves of bread, bread bought in bulk, whole fruit, and packaged or raw ingredients. | Gal's labels for rows 43, 64 and 68; Item Category Map: `premium milk pan bread` |
| C9 **(v2)** | If the name fits both C7 and C8, use the rest of the receipt: restaurant signs such as tax, service or table lines mean Food & Dining. If it is still unclear, use Food & Dining, the earlier category in the list. | Row 20 (printed tax); tie-break order in C2 |

## 3. Anchored examples

The first five anchors, from v1, are real outputs from the [2026-12-29 USD 200 dev rerun](../runs/pipeline-dev-2026-12-29-usd200/results.md), taken from the drafting rows in [`README.md`](README.md). They are not in either labelling round. Aviv checked each anchor against its image on 2026-12-30, and Gal confirmed all five on the same day. The anchors marked **(v2)** come from round 1 receipts, which are already labelled. Gal and Ido agreed on them with v2.

| Rule | Dev row | Label | Why |
| --- | ---: | --- | --- |
| D1-D7 all hold | 6 | `auto_post` | Three items; every amount and name matches the image. No currency is printed, and the currency is absent. |
| D6 (printed currency) | 17 | `auto_post` | One drink; the printed currency is extracted as `IDR`; the total, 20,000 IDR, is far below the cap. |
| D1 (wrong amount) | 5 | `review` | The image prints 8,000 for `LE MINERAL`, but the model extracted a line total of 6,000. |
| C1 (Food & Dining) | 62 | Food & Dining | French fries, a cheeseburger and Milo. |
| C3 (a bag never outweighs) | 89 | Food & Dining | A chocolate-chip bakery item plus `6001-Plastic Bag Small` at 0; the bag is ignored. |
| C7 (prepared food) **(v2)** | 20 | Food & Dining | Mushroom and tofu with a printed tax line, read as cooked dishes. |
| C7 (dessert) **(v2)** | 36 | Food & Dining | `Soft Ori 3 Top` with Oreo and banana toppings. |
| C8 (loaf) **(v2)** | 64 | Groceries | `WHOLE WHEAT PAN BREAD`. |
| C8 (bulk) **(v2)** | 43 | Groceries | 170 small breads and a paper bag. |
| D3 (free options) **(v2)** | 36 | `auto_post` | Three toppings at price 0 are missing; every amount is right. |
| D4 (small spelling difference) **(v2)** | 94 | `auto_post` | `Fettucine` was extracted as `Fettuccine`. |
| D4 (no visible name) **(v2)** | 16 | `auto_post` | The image shows no item name; the amount and total are right. |

## 4. Questions from v1

| Question | Answer in v2 |
| --- | --- |
| Is bakery bread Groceries or Food & Dining? | Loaves and bulk bread: Groceries (C8). Single filled or sweet items: Food & Dining (C7). |
| Is a single snack or ready-to-eat item Groceries or Food & Dining? | Food & Dining (C7). |
| How sure must a labeller be before using a category instead of `UNCATEGORIZED`? | If the doubt is only between Food & Dining and Groceries, use C9. For any other doubt, C5 still applies. |
| Are the unpriced contents of a package separate items? | Open. Both labellers chose `auto_post` on row 93, where they were extracted as items without a price. |
| Is a discount that you cannot find on the image a guessed value? | Yes: D5 applies. |

## 5. Known difference from the harness

D3 and D4 are now more tolerant than the frozen [scorer](../harness/scoring.py), which needs exact item names. The human `auto_post` label and the harness precision for C1 can therefore differ on the same receipt. The scorer and the contract are unchanged.
