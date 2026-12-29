# Milestone 2, Step 1: Build the ReceiptLens AI component

The AI reads receipt images and suggests an expense category when the Item Category Map has no match. Deterministic code validates the amounts and decides whether to auto-post or send the receipt to human review.

## Implementation checklist

### 1. Define the contracts

- [x] Define typed Pydantic models for receipts, line items, categories and decisions. Use exact decimals for amounts and distinguish missing values from zero.
- [x] Write the first DSPy prompt signatures as a team, without AI assistance.
- [x] Write the first retry and fallback policy without AI assistance.
- [x] Commit both first versions before AI critique. Link the commits, critique and accepted or rejected changes in `docs/m2-first-versions.md`.

### 2. Build the pipeline

- [x] Implement image extraction with a vision-language model. Validate every response and never guess unprinted fields.
- [x] Implement deterministic arithmetic checks for line items, subtotal, tax, service charge, discount and total.
- [x] Implement bounded arithmetic retries. Send the image and the exact mismatch, and preserve the original and revised extractions for comparison.
- [x] Run Tesseract OCR with regex independently to read the total and date.
- [x] Implement all five auto-post checks: arithmetic, completeness, date, amount and currency, and agreement with the second reader. Record every failed check and its reason.
- [x] Implement categorization. Check the Item Category Map first. Only if no item matches, send the item names and allowed categories to the text model.
- [x] Connect the steps into a pipeline. Keep model SDKs out of the deterministic domain code.

### 3. Test, measure and document

- [ ] Trace every model call with OpenTelemetry. Record the model ID, token counts, cost, latency and retry index.
- [ ] Test every deterministic step and failure mode with stubbed or replayed model responses. Never call a live model in unit tests.
- [ ] Optimize the DSPy program, save the compiled artifact in `artifacts/`, record optimization cost and compare both versions on the same receipts.
- [ ] Document the pipeline in `docs/m2-decomposition.md`. Mark each step as deterministic (D) or model-based (L). Describe what each step validates, what can fail, what gets recorded and what happens next.

**Before the first full `dev` run** of the submission candidate, commit `eval/contract.yaml` and tag that commit `m2-contract`. Write predictions in `docs/journal.md` before each evaluation or experiment. Keep `test` sealed for one final scored run.

## Example: why arithmetic alone is not enough

Suppose a receipt shows a latte for 30,000 IDR, a sandwich for 50,000 IDR, tax of 8,000 IDR and a total of 88,000 IDR. The model reads the total as 85,000 IDR.

| Extraction | Arithmetic | Interpretation |
| --- | --- | --- |
| First attempt | 80,000 + 8,000 != 85,000 | The mismatch triggers a retry. |
| Retry corrects the total | 80,000 + 8,000 = 88,000 | Genuine repair: the amounts match the image. |
| Retry changes the tax | 80,000 + 5,000 = 85,000 | False repair: the numbers add up but the receipt is still wrong. |

Compare retry results against independently verified values, not just the arithmetic check.

## Offline test cases

| Scenario | Expected behavior under the M1 specification |
| --- | --- |
| All five checks pass on the first extraction | Auto-post. |
| A required field is missing | Route to review with `incomplete`. |
| The model response fails schema validation | Route to review with `validation_failed`. |
| Arithmetic still fails after the retry limit | Route to review with `arithmetic_failed`. |
| Arithmetic passes only after a retry | Route to review until retry promotion is enabled. |
| Model calls time out repeatedly | Route to review with `extraction_failed` after the attempt limit. |
| Tesseract disagrees on the total or date | Route to review with `second_reader_mismatch`. |
| Tesseract finds neither field | Mark the check not applicable. Do not block posting. |
| At least one item matches the map | Choose by matched spend without calling the category model. |
| No item matches the map | Call the text model and flag the category for confirmation. |
| Category call fails or returns an invalid category | Use `UNCATEGORIZED` without blocking posting. |
| The same inputs and settings are evaluated twice | Return identical decisions and reasons. |

## References

- [Milestone 2 requirements](../Instructions/Milestone_2.md)
- [ReceiptLens design](../openspec/changes/m1-receipt-ledger-requirements/design.md)
- [Arithmetic retry experiment](verifiability.md#6-project-hook-arithmetic-guided-retry)
