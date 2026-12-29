# Design

Bags and Fees describe extra lines on a receipt, not what the purchase was for. Treating them as ordinary categories would let a 500 IDR bag decide a receipt full of unmapped food. So they decide only when nothing else on the receipt is named, which is when they really are the whole purchase.

The LLM sees only the names not mapped to Bags or Fees. A bag name adds no information about the purchase, and it would invite the model to answer Bags.

Appending the two categories after `Other` keeps the v1 tie-break order for all existing categories.

- **Alternative 1:** leave bag and fee rows unmapped (no new categories). Rejected by the team: bags and fees would then be invisible in reports. It would win if the team decides that category reports never need them.
- **Alternative 2:** keep the plain largest-spend rule with Bags and Fees as ordinary categories. Rejected: 25 of 800 `train` receipts would be categorized wrongly from the map, without confirmation.
- **The agent proposed** leaving the bag rows blank; **the team chose** separate Bags and Fees categories, so that these lines stay visible in the ledger.
