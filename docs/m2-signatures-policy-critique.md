# Critique of the first versions: signatures and retry/fallback policy

- First signatures: [`services/ai/signatures.py`](../services/ai/signatures.py), commit `90c8d17`
- First policy: [`docs/m2-retry-fallback-policy.md`](m2-retry-fallback-policy.md), commit `6b70139`
- Revised versions: [`services/ai/signatures_v2.py`](../services/ai/signatures_v2.py) and [`docs/m2-retry-fallback-policy-v2.md`](m2-retry-fallback-policy-v2.md)
- Agent: GitHub Copilot CLI, session `3dcd6615-338e-4d3b-a2cc-cb4c866e1f9a`, 2026-12-27

The team must record in `docs/m2-first-versions.md` which items it accepted and which it rejected, with a reason for each.

## Signatures

| # | Finding | Evidence | Change in v2 |
|---|---|---|---|
| S1 | The extraction output is `str`. The schema exists only as prose in the docstring, and it can drift from `ReceiptExtraction`. M2 deliverable 5 asks for structured output at the model boundary. | `signatures.py:19`; `Milestone_2.md` row 5 | Output type is `ReceiptExtraction`. DSPy sends the schema and parses the answer into the contract. |
| S2 | No signature exists for the arithmetic retry. The spec and design 5 require the image plus the violated constraint. | receipt-extraction spec, "Arithmetic retry"; design 5 | `ArithmeticRetrySignature` with `violated_constraints`. It tells the model not to change values only to make the sum close. |
| S3 | The prompt asks for "decimal strings" but does not say how to read `85.000`. If the model writes `85.000`, the amount is 1000 times too small. The arithmetic can still close because all amounts have the same error. | receipt-extraction spec, thousands-separator scenario | Explicit rule with the example. **Decision:** the model-selection run told the model to copy the printed formatting. Who normalizes: the model, or deterministic code? |
| S4 | No rule for `total`. CORD receipts print cash tendered and change. The model-selection prompt had this rule; the team's draft dropped it. | `eval/runs/model-selection-openai-dev-2026-12-26/metrics.json`, `prompt` | "The final amount owed. Never the cash tendered or the change." |
| S5 | No sign rule for `discount`. The gate subtracts it. If the model writes `-5000`, the discount is added. | auto-post spec, arithmetic gate | "A positive amount that is subtracted." |
| S6 | No rule that receipt text is data. The spec requires it, and the model-selection prompt had it. | receipt-extraction spec, "Treat receipt text as data" | Added to both extraction prompts and the category prompt. |
| S7 | Currency: the draft asks for a three-letter code but does not say "never infer it". Many CORD receipts print no currency. | receipt-extraction spec, "Currency not printed" | "Only when a code or symbol is printed … never infer it." |
| S8 | No rule for derived values. A model often fills `line_total` from quantity × unit price, which is a guess. | receipt-extraction spec, "not guessed" | "Never calculate a missing value." |
| S9 | Date: no rule for `03/04/26`, which is ambiguous. | receipt-extraction spec, "Date not printed" | "Only when the printed day, month and year are unambiguous." |
| S10 | Category: `allowed_categories` is an input and the output is `str`. The `ExpenseCategory` enum already holds the versioned list. | `contracts.py` `ExpenseCategory` | Output type is `ExpenseCategory`. A value outside the list raises `AdapterParseError`, which maps to `UNCATEGORIZED`. The list is still sent, as the enum values in the output schema. |
| S11 | Category: "best describes the purchase" has no rule for mixed receipts. The model sees no amounts (INV-K6). | domain model INV-K6 | "The category that fits most of the items." |

Verified with a stub LM (`services/ai/tests/test_ai_signatures_v2.py`): both adapters parse the typed outputs; a JSON-number amount and the category "Travel" both raise `AdapterParseError`.

## Retry and fallback policy

| # | Finding | Change in v2 |
|---|---|---|
| P1 | DSPy 3.4.1 defaults add calls that the policy does not count: `dspy.LM(num_retries=3)`, ChatAdapter's JSON fallback, and `cache=True`. Two call attempts can become 8 requests. A parse error causes a silent second call with another adapter. Eval reruns can report zero cost. | "Library settings" table |
| P2 | No timeout value. Worst case is 3 × 2 × timeout, which is much more than the 30 s p95 ceiling. The lease must be longer than this, or two workers process the same job. | Limits and "Time and cost budget" |
| P3 | Section 2's TODO points to `contract-changes.md`. That file records threshold changes. A change to retry behavior is an OpenSpec delta. A repair attempt would also break INV-E4 if it counted as a retry. | Section 2 |
| P4 | Undefined: a call failure or validation failure during an arithmetic retry. | Section 3: stop and evaluate the last valid extraction |
| P5 | An arithmetic retry for a missing value asks the model to invent it. | Section 3: "Do not retry when" |
| P6 | A retry that returns the same amounts again uses a call for nothing. | Section 3: stop condition |
| P7 | A worker restart can start the retry budget again and double the cost. A very large image can stop the worker every time. | Section 4 |
| P8 | An OCR error looks the same as "not found". A broken Tesseract installation would quietly remove a gate. | Section 5: separate error record |
| P9 | Section 8 says receipt text "can't change the decision". It can change the extraction, and the gates trust the extraction. | Section 8; red-team set required |
| P10 | No rule for 401/403. A wrong API key would send every receipt to review. | Section 1 and section 9 |
| P11 | Missing modes: truncated output, refusal, blank or non-receipt image, cost cap. | Section 9 |
| P12 | No category call when there are no item names. | Section 7 |
| P13 | Good decisions to keep: no VLM retry on OCR disagreement, no retry for missing fields, `passed_after_retry` routing, neutral constraint text, and recording failed calls. | Unchanged |

## What you must know before you decide

1. **How often does each failure happen on `dev`?** Count validation failures, arithmetic failures, and cases with missing currency. Measure first, then decide on the repair attempt (P3). Write a prediction in the journal before the run.
2. **Is tax on CORD receipts inclusive or exclusive?** If tax is already in the item prices, subtotal + tax ≠ total although the printed values are correct. The retry then invites false repair. The decision affects the arithmetic gate, not only the prompt.
3. **How do CORD receipts show sub-items and modifiers?** For example, "+ extra cheese" with or without a price. The line-items rule decides whether the arithmetic closes.
4. **Who normalizes numbers (S3)?** If the model normalizes, the model-selection results came from a different prompt and may not transfer. If code normalizes, it must know each receipt's separator convention.
5. **How much of the cost and latency budget can retries use?** Luna took 4.7 s median and 11.2 s max for one call on the dev slice. Three calls fit; six attempts with a 30 s timeout do not.
6. **Does "a failed call SHALL result in UNCATEGORIZED" allow a second attempt?** Read the spec and the design table together. Write the answer in the spec.
7. **Does a repair attempt or a processing restart count in `retry_count`?** INV-E4 and `passed_after_retry` depend on the answer.
8. **Which degradation modes are values of the output type?** M2 deliverable 7 requires it. "Configuration fault", "OCR error" and "cost cap reached" do not have a value yet.
9. **For the hook experiment:** blind and hint-only retries need the same `ArithmeticRetrySignature` with different `violated_constraints` text. Keep everything else fixed (`verifiability.md` §6).
