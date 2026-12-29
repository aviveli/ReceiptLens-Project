# Proposal

## Why

While seeding the Item Category Map from CORD `train`, the team found plastic bags (`plastik 25`, `6001 plastic bag small`) and take-away charges (`take away charge`, `charge ta`) among the 150 most frequent items. None of the v1 categories fits them. The team decided to give them their own categories instead of leaving them unmapped.

A check on the 800 `train` receipts showed a side effect. If Bags and Fees took part in the largest-spend rule, 25 receipts (3%) would be categorized Bags or Fees from the map. In each of them the food items were not in the map but the bag was (for example `vandoolen` + `plastik 25`). No LLM call would happen and no confirmation would be asked. The team therefore decided that Bags and Fees never outweigh other items.

## What Changes

- The fixed category list becomes **version 2**: v1 plus `Bags` and `Fees`, appended after `Other`, so every v1 tie-break is unchanged.
- Bags and Fees are *secondary* categories. The largest-spend rule runs over the other matched categories. A receipt is categorized Bags or Fees from the map only if every named item maps to Bags or Fees.
- When no other item matches, the LLM receives only the names that are not mapped to Bags or Fees.

## Impact

- Spec: expense-categorization, requirements "Fixed category list", "Item Category Map first" and "LLM fallback when no item matches".
- Code: `ExpenseCategory` in `services/ai/contracts.py`; `categorize` in `services/ai/categorization.py`; `scripts/check_category_fallback.py`.
- Data: `eval/config/item-category-map.csv` (7 Bags rows, 2 Fees rows).
- Archive order: archive `m1-receipt-ledger-requirements` first, because this change modifies its requirements.
