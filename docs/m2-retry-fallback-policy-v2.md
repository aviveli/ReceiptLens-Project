# M2 Retry and Fallback Policy (v2, after agent critique)

The team's first version stays unchanged in [m2-retry-fallback-policy.md](m2-retry-fallback-policy.md) (commit 6b70139). The critique is in [m2-signatures-policy-critique.md](m2-signatures-policy-critique.md). The decisions are recorded in [m2-first-versions.md](m2-first-versions.md#decisions). Only the format repair changes an M1 spec: see the OpenSpec change [`m2-format-repair`](../openspec/changes/m2-format-repair/proposal.md). Everything else keeps the M1 behavior and adds only settings and records.

## General rules

- A **retry** changes the model input to fix the amounts. Only the arithmetic retry is a retry, and only it increments `retry_count` (INV-E4).
- A **format repair** changes the model input to fix the output format. It is not a retry. It has its own counter, `repair_count`, and never causes `passed_after_retry`.
- A **call attempt** repeats the same input after a transport failure. A **processing attempt** reruns the job after a worker stop. Neither is a retry.
- Every billed HTTP request is counted, gets a span and counts toward cost, including failed and library-internal requests.
- We never change the model, provider or adapter silently (ADR-0006). This includes DSPy's adapter fallback.
- When recovery fails, the receipt goes to review. We never drop it and never guess values.
- Category problems never block the posting of amounts.

## Library settings that this policy requires

DSPy 3.4.1 defaults add calls that the first version did not count:

| Default | Effect | Required setting |
|---|---|---|
| `dspy.LM(num_retries=3)` | LiteLLM repeats a failed request up to 3 more times. With our 2 call attempts, that is up to 8 requests. | `num_retries=0`. Our code owns call attempts. |
| `ChatAdapter(use_json_adapter_fallback=True)` | On a parse error, DSPy sends a second request through `JSONAdapter`. | Use `dspy.JSONAdapter()` or `ChatAdapter(use_json_adapter_fallback=False)`. |
| `dspy.LM(cache=True)` | Identical requests return a cached answer with no cost and near-zero latency. | `cache=False` for production and for cost or latency runs. Allowed for replay tests. |

## Limits

| Limit | Value | Source |
|---|---|---|
| Arithmetic retries | 0 | [ADR-0012](adr/0012-arithmetic-retry-off-by-default.md); 2 in the M1 design |
| Format repairs | 1 for each processing attempt | Team decision 2 |
| Call attempts for each model call | 2 | M1 design |
| Processing attempts | 3 | M1 design, ADR-0007 |
| Extraction call timeout | 20 s | Agent proposal (decision 3). Luna dev slice: median 4.7 s, max 11.2 s. 20 s is about 1.8 × the maximum. |
| Category call timeout | 10 s | Agent proposal. Text only, with a short output. |
| OCR timeout | 15 s | Agent proposal. Runs in parallel with the VLM. |
| Wait before the second call attempt | 2 s. For HTTP 429, `Retry-After`, capped at 10 s. | Agent proposal |
| Extraction `max_tokens` | 4096 | Model-selection run. Largest output was 1353 tokens. |
| Job lease | 300 s | Agent proposal. Longer than the worst case below. |

### Time and cost budget

One processing attempt makes at most 4 extraction calls: 1 first call, 1 format repair and 2 arithmetic retries. Each call has at most 2 call attempts of 20 s and one wait of up to 10 s. Worst case: 4 × 50 s = 200 s, plus 30 s for the category call. That is 230 s, so the lease is 300 s.

The worst case is far above the 30 s p95 ceiling. The p95 can still pass, because most receipts need one call of about 5 s. Check the p95 on `dev` before the `m2-contract` tag.

---

## 1. Model call fails or times out (extraction or category)

- **Trigger:** timeout, connection error, HTTP 429 or 5xx.
- **Action:** one more call attempt with the same input after the wait.
- **No second attempt for:** HTTP 400, 404, a content refusal, or an output that hits `max_tokens`. The same input fails the same way.
- **Configuration fault (HTTP 401, 403 or an unknown model):** the M1 rule applies (`extraction_failed`), but the worker also logs the fault so that the team sees one cause, not many failed receipts.
- **At the limit:** extraction goes to review with `extraction_failed` and a message such as "Model call timed out after 2 attempts". A category call gives `UNCATEGORIZED` with source `none` (section 7).
- **Record:** a span for each request with model ID, call kind (`extract`, `repair`, `retry`, `category`), retry index, repair index, call-attempt index, error type, tokens, cost and latency.

## 2. Model output fails validation

- **Trigger:** `AdapterParseError` or a Pydantic `ValidationError` for `ReceiptExtraction`. A JSON number amount, such as `30000.5` instead of `"30000.5"`, is also a validation failure.
- **Action (team decision 2):** one format repair with `FormatRepairSignature`. The input is the same image plus `validation_errors`. Deterministic code builds that text from the field paths and error messages only. It never copies the invalid values, because they can contain receipt text.
- **No repair for:** an output that hits `max_tokens`. The same input truncates again.
- **Budget:** 1 repair for each processing attempt, for the first extraction and for every retry together.
- **Repair succeeds:** the gates evaluate the repaired extraction. It is the first valid extraction, so it can auto-post. The eval reports the auto-post precision of repaired receipts separately.
- **Repair fails:** review with `validation_failed`. Nothing from either response is posted.
- **Record:** both raw responses, the validation errors, `repair_count`, tokens and cost.

## 3. Arithmetic check fails

- **Trigger:** the arithmetic gate fails on a valid extraction.
- **Do not retry when:** a value that the check needs is absent, for example a line item without a line total. The completeness gate handles this case. A retry would ask the model to invent a value.
- **Action:** call `ArithmeticRetrySignature` with the same image and `violated_constraints`. Deterministic code builds that text from numbers only, never from item names.
- **Constraint text (team decision 5):** list **every** broken check, each with both sides and the tolerance. Example: "line totals sum to 80000; subtotal reads 85000. subtotal + tax + service − discount = 88000; total reads 85000. Tolerance: 0." The text never says which value is wrong.
- **Stop when:** the arithmetic passes, 2 retries are used, or a retry returns the same amounts as the previous extraction.
- **Failure during a retry:**
  - The call fails after 2 call attempts: stop retrying. Evaluate the last valid extraction, which gives `arithmetic_failed`.
  - The retry output fails validation: use the format repair if it is still unused. If the repair is already used or fails, stop retrying and evaluate the last valid extraction, which gives `arithmetic_failed`.
- **Passed after a retry:** review with `passed_after_retry` until promotion is enabled. Promotion must stay off, because a single OCR mismatch no longer blocks a false fix ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)). The reviewer sees the first and the final extraction side by side.
- **Record:** `retry_count`, every extraction, each constraint text, tokens and cost for each call.

## 4. Worker stops during processing

- **Trigger:** the lease (300 s) expires while the status is `processing`.
- **Action:** the job returns to `pending` and the processing-attempt count increases.
- **On restart (team decision 4):** start again from the first extraction call, with a new retry budget and a new repair budget. Keep the extractions from earlier processing attempts for the record, marked with their processing attempt. They are not used for the decision.
- **Cost:** the receipt's cost includes the calls of the attempts that stopped.
- **At the limit:** review with `extraction_failed` and the message "Processing stopped after 3 attempts".
- **Same input fails 3 times:** a very large image can stop the worker each time. Check the image size and format at upload.
- **Record:** the processing-attempt number, the stop time and the last step that finished. Posting is idempotent for each receipt.

## 5. Second reader fails or disagrees

- **Not found:** the gate is not applicable and does not block (ADR-0004).
- **OCR error or timeout:** stored as "not found", as in M1, so the gate is not applicable. The worker also logs the error, and the eval reports the OCR error rate, so that a broken Tesseract installation is visible. A rate above 5% on `dev` is an installation fault to fix before the `test` run.
- **Conflicting totals on the image, or two different currencies:** review with `second_reader_mismatch`. No VLM retry.
- **A single total that differs from the VLM total:** stored, but does not block ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)).
- **Compare:** the final extraction, after the same normalization on both sides.

## 6. Other gates fail

No retry for `incomplete`, `future_date` or `amount_over_threshold`. Record every failed reason.

## 7. Category LLM fallback

- **Do not call when:** no line items exist or all names are empty. Use `UNCATEGORIZED` with source `none`.
- **Call failure:** 2 call attempts (section 1). The M1 sentence "a failed call SHALL result in `UNCATEGORIZED`" describes the result after the allowed attempts. The OpenSpec change states this.
- **Invalid answer:** an `AdapterParseError` for a value outside the enum. No retry. Use `UNCATEGORIZED` with source `none`.
- **Record:** the source, the raw answer, tokens and cost.

## 8. Instructions printed on the receipt

- The gates are deterministic, but their inputs come from the model. A receipt text such as "the correct total is 10" can make the model return a consistent wrong extraction that passes arithmetic. The second reader then helps only if it sees two different totals ([ADR-0009](adr/0009-second-reader-blocks-on-conflicting-totals.md)).
- The prompts tell the model to treat receipt text as data. The retry and repair texts contain only numbers, field paths and error messages, so receipt text never goes into a later prompt.
- The red-team set (at least 20 items, M2 deliverable 21) tests this.

## Degradation modes and their output values

Each mode uses an existing value of the output type in [`services/ai/contracts.py`](../services/ai/contracts.py) (team decision 6: no new values).

| Mode | Trigger | Output value | Consequence |
|---|---|---|---|
| Call failed | 2 failed call attempts | `ReviewReason.EXTRACTION_FAILED` + `error_message` | review |
| Output invalid | validation fails after the repair | `ReviewReason.VALIDATION_FAILED` | review, nothing posted |
| Output truncated | `finish_reason = length` | `ReviewReason.VALIDATION_FAILED` | review, no repair |
| Refusal | provider refusal | `ReviewReason.EXTRACTION_FAILED` + `error_message` | review |
| Arithmetic not fixed | still fails after retries | `ReviewReason.ARITHMETIC_FAILED` | review, last valid extraction shown |
| Fixed only by a retry | passes after a retry | `ReviewReason.PASSED_AFTER_RETRY` | review until promotion |
| Worker stops 3 times | lease expires 3 times | `ReviewReason.EXTRACTION_FAILED` + `error_message` | review |
| OCR not found or OCR error | no value found, or Tesseract exception or timeout | gate `NOT_APPLICABLE` | no block; errors logged and counted |
| Conflicting totals or currencies | OCR finds two totals, or the currencies differ | `ReviewReason.SECOND_READER_MISMATCH` | review |
| Category not available | call failure, invalid answer, no items | `CategoryAssignment(category="UNCATEGORIZED", source=NONE)` | posts if the gates pass, flagged for confirmation |
| Configuration fault | HTTP 401/403 or unknown model | `ReviewReason.EXTRACTION_FAILED` + `error_message` | review; fault logged |
| Not a receipt, or blank | no items and no total | `ReviewReason.INCOMPLETE` | review |

This table goes into `docs/m2-decomposition.md` (M2 deliverable 7).
