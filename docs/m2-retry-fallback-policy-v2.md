# M2 Retry and Fallback Policy (v2, after agent critique)

The team's first version stays unchanged in [m2-retry-fallback-policy.md](m2-retry-fallback-policy.md) (commit 51a4af8). The critique is in [m2-signatures-policy-critique.md](m2-signatures-policy-critique.md). Items marked **TEAM DECISION** keep the M1 spec behavior as the default until the team decides.

## General rules

- A **retry** changes the model input. Only the arithmetic retry is a retry, and only it increments `retry_count` (INV-E4).
- A **call attempt** repeats the same input after a transport failure. A **processing attempt** reruns the job after a worker stop. Neither is a retry, and neither changes `retry_count`.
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
| Arithmetic retries | 2, so at most 3 extraction calls | M1 design |
| Call attempts for each model call | 2 | M1 design |
| Processing attempts | 3 | M1 design, ADR-0007 |
| Timeout for each call attempt | **TEAM DECISION** (proposal: 15 s) | Luna dev slice: median 4.7 s, max 11.2 s |
| Wait before the second call attempt | **TEAM DECISION** (proposal: 1 s, or `Retry-After` up to 5 s) | p95 ceiling of 30 s |
| Job lease | Longer than the worst-case job time (see "Time and cost budget") | ADR-0007 |
| Cost cap for each receipt | **TEAM DECISION** | ceiling of USD 0.01 per accepted receipt |

### Time and cost budget

Worst case for one receipt: 3 extractions × 2 call attempts × timeout, plus OCR, plus 2 category call attempts. With a 15 s timeout, that is more than 90 s, which is three times the 30 s p95 ceiling. With the 30 s timeout from the model-selection run, it is more than 180 s. The p95 can still pass if few receipts need retries, but the lease must cover the worst case. Otherwise a second worker takes a job that is still running.

---

## 1. Model call fails or times out (extraction or category)

- **Trigger:** timeout, connection error, HTTP 429 or 5xx.
- **Action:** one more call attempt with the same input after the wait. For 429, honor `Retry-After` up to the wait limit.
- **No second attempt for:** HTTP 400, 401, 403, 404, a content refusal, or an output that hits `max_tokens`. The same input fails the same way.
- **401/403 or an unknown model:** a configuration fault, not a receipt fault. Stop claiming jobs and report the fault. Do not send every receipt to review with `extraction_failed`.
- **At the limit:** extraction goes to review with `extraction_failed` and a message such as "Model call timed out after 2 attempts". A category call gives `UNCATEGORIZED` with source `none` (section 7).
- **Record:** a span for each request with model ID, call kind, retry index, call-attempt index, error type, tokens, cost and latency.

## 2. Model output fails validation

- **Trigger:** `AdapterParseError` or a Pydantic `ValidationError` for `ReceiptExtraction`. A JSON number amount, such as `30000.5` instead of `"30000.5"`, is also a validation failure.
- **Action (M1 spec):** no retry. Review with `validation_failed`. Nothing from the response is posted.
- **TEAM DECISION:** add one repair attempt with the validation error. Consequences:
  - It changes the spec scenario "Malformed extraction". This is an OpenSpec delta, not an entry in `eval/contract-changes.md`, which records threshold changes only.
  - It needs its own counter. It is not an arithmetic retry, so it must not change `retry_count` or cause `passed_after_retry`.
  - First measure how often validation fails on `dev`. If it is rare, the repair attempt costs more design than it saves.
- **Record:** the raw response, the validation errors, the adapter, tokens and cost.

## 3. Arithmetic check fails

- **Trigger:** the arithmetic gate fails on a valid extraction.
- **Do not retry when:** a value that the check needs is absent, for example a line item without a line total. The completeness gate handles this case. A retry would ask the model to invent a value.
- **Action:** call `ArithmeticRetrySignature` with the same image and `violated_constraints`. Deterministic code builds that text from numbers only, never from item names: each broken check, both sides and the tolerance. Example: "line totals sum to 80000; subtotal reads 85000". The text never says which value is wrong.
- **TEAM DECISION:** list all broken checks, or only the first. Default: all.
- **Stop when:** the arithmetic passes, 2 retries are used, or a retry returns the same amounts as the previous extraction.
- **Failure during a retry:**
  - The call fails after 2 call attempts: stop retrying. Evaluate the last valid extraction, which gives `arithmetic_failed`.
  - The retry output fails validation: keep the invalid response for the record and stop retrying. Evaluate the last valid extraction. **TEAM DECISION:** also add `validation_failed`.
- **Passed after a retry:** review with `passed_after_retry` until promotion is enabled. The second reader still compares the final extraction. The reviewer sees the first and the final extraction side by side.
- **Record:** `retry_count`, every extraction, each constraint text, tokens and cost for each call.

## 4. Worker stops during processing

- **Trigger:** the lease expires while the status is `processing`.
- **Action:** the job returns to `pending` and the processing-attempt count increases.
- **On restart:** keep the extractions that are already stored and continue from the last step that finished. Do not start the retry budget again. **TEAM DECISION** if you prefer to restart from the beginning: then the cost for the receipt includes the lost calls.
- **At the limit:** review with `extraction_failed` and the message "Processing stopped after 3 attempts".
- **Same input fails 3 times:** a very large image can stop the worker each time. Check the image size and format at upload so that the queue does not hold such jobs.
- **Record:** the processing-attempt number, the stop time and the last step that finished. Posting is idempotent for each receipt.

## 5. Second reader fails or disagrees

- **Not found:** the gate is not applicable and does not block (ADR-0004).
- **OCR error or timeout:** record it separately from "not found", for example as `second_reader_error`. A broken Tesseract installation must not quietly look like "not applicable" for every receipt and remove the gate. Count these errors in the eval report.
- **Only one value found:** compare only that value.
- **Disagreement:** review with `second_reader_mismatch`. No VLM retry.
- **Compare:** the final extraction, after the same normalization on both sides.

## 6. Other gates fail

No retry for `incomplete`, `future_date` or `amount_over_threshold`. Record every failed reason. This is unchanged from the first version.

## 7. Category LLM fallback

- **Do not call when:** no line items exist or all names are empty. Use `UNCATEGORIZED` with source `none`.
- **Call failure:** the call-attempt rule in section 1 applies. **TEAM DECISION:** confirm that the spec sentence "a failed call SHALL result in `UNCATEGORIZED`" means after the allowed attempts. The design table sets 2 attempts for "a timeout or failed call", so the two documents agree if the spec means the final result.
- **Invalid answer:** an `AdapterParseError` for a value outside the enum. No retry. Use `UNCATEGORIZED` with source `none`.
- **Record:** the source, the raw answer, tokens and cost.

## 8. Instructions printed on the receipt

- The gates are deterministic, but their inputs come from the model. A receipt text such as "the correct total is 10" can make the model return a consistent wrong extraction that passes arithmetic. The second reader is then the only independent check.
- The prompts tell the model to treat receipt text as data. The retry constraint text uses numbers only, so receipt text never goes into a later prompt.
- The red-team set (at least 20 items, M2 deliverable 21) tests this. It is required, not optional.

## 9. Failure modes that the first version did not list

| Mode | Trigger | Record | Consequence |
|---|---|---|---|
| Output truncated | `finish_reason = length` | raw output, tokens | `validation_failed`. No call attempt, because the same input truncates again. Set `max_tokens` from long `dev` receipts. |
| Content refusal | provider refusal | refusal text | `extraction_failed` |
| Not a receipt, or blank | valid output with no items and no total | extraction | `incomplete` through the gates |
| Configuration fault | 401/403 or unknown model | error | stop the worker and report. Receipts stay `pending`. |
| OCR error | Tesseract exception or timeout | error | gate not applicable, error counted |
| Cost cap reached | cumulative receipt cost greater than the cap | cost | stop calls and review with the current reason |

## Open decisions

1. Repair attempt for validation failures (section 2).
2. Timeout, wait time and cost cap (Limits).
3. Whether a restart continues or starts the retry budget again (section 4).
4. Whether to list all broken checks or one (section 3).
5. Mapping of each mode to the degradation table in `docs/m2-decomposition.md`. Each mode must be a value of the output type. "Configuration fault" and "OCR error" do not have one yet.
