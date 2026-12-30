# ADR-0011: Use models only to read the receipt and to suggest a category

- **Status:** Proposed. The agent drafted this from the code and the measurements. **TEAM: confirm, and replace the marked reasons with your own.**
- **Date:** 2026-12-30
- **Milestone:** M2

## Context

The component turns a receipt photo into posted or reviewed values and a category. Each step can be deterministic code (D) or a model call (L). The [decomposition](../m2-decomposition.md) shows the steps, contracts and failure modes.

A model is needed where the input varies too much for rules: Tesseract with regex read 2 of 98 totals on `dev`, and the model read 95. A model is a poor choice where the answer can be calculated or must be repeatable, such as adding amounts or deciding whether to post.

## Alternatives considered

| Option | Why not chosen | When it would win |
| --- | --- | --- |
| **One model call returns the values, the category and the posting decision** | The posting decision would depend on model output that cannot be checked or repeated exactly. Text printed on a receipt could influence it. | If posting mistakes were cheap and one call had to do everything |
| **OCR first, then a text model** | Tesseract found a total on only 3 of 100 `dev` photos, so the text model would rarely see it. | If the inputs were clean scans or PDFs |
| **Two vision calls: copy the text, then structure it** | More cost and time for each receipt. Not measured. | If most errors came from structuring correctly copied text |
| **A model for every category** | On `dev`, the Item Category Map was right on 24 of 26 receipts and the model on 54 of 70. These are different receipts, so this is not a direct comparison. | If the map were rarely matched or often wrong |

**TEAM: which of these did you consider, and which was your second choice?**

## Decision

1. **L – read the receipt:** one vision call returns a typed `ReceiptExtraction`.
2. **L – repair the format:** at most one more call, only after a schema error.
3. **D – check and decide:** arithmetic, completeness, amount limit and second reader. The model never decides whether to post.
4. **D – look up the category** in the Item Category Map.
5. **L – suggest a category:** only if no item matches. The model sees item names, not the image or amounts.

A fourth model step, the arithmetic retry, exists but is off ([ADR-0012](0012-arithmetic-retry-off-by-default.md)).

The split falls where the evidence changes. Reading needs the image. Checking needs only the values. A category needs only the item names.

## Consequences

- **Positive:** posting rules are tested without a model, and the same input always gives the same decision.
- **Positive:** each failure has a named mode, and the category cannot block or allow posting.
- **Negative:** the checks see only what the model read. On `dev` row 69 the model calculated the tax as 15,150 instead of reading 15,908. The amounts still added up, so the receipt was auto-posted with a wrong total.
- **Negative:** without the image, the category step can misread a short item name.

## Revisit when

- Wrong values that still add up become common. An independent second model reading would then be worth its cost.
- Another category approach is clearly better than the current 81 of 100. Always answering Food & Dining would score 87 of 100 on these labels.
- **TEAM: add your own condition.**
