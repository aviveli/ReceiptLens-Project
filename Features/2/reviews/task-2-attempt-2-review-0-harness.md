---
producer: "review-code"
schema_version: 1
tier: "Low"
contract: "direct"
execution_backend: "copilot-cli"
attempt: 2
stage_attempt: null
round: 0
timestamp: "2026-12-29T12:20:01Z"
outcome: "issues_found"
reviewer_model: "gpt-6.3-astra"
input_sha256: "05726ef93c7ee8c51adb50a493a0ddd53bc46055393dfdbc4632591a6d197d2f"
---

## Provenance Summary
- **Tier**: Low
- **Round**: 0 (harness, not a lens)
- **Outcome**: issues_found

## Provenance Checklist
- [x] Input snapshot recorded: SHA-256 `05726ef93c7ee8c51adb50a493a0ddd53bc46055393dfdbc4632591a6d197d2f`.
- [x] Supplied harness response or failure diagnostic preserved below.

## Harness Response

## Review Summary
- **Round**: 0
- **Theme**: Low harness review
- **Mode**: resolved-plan
- **Model**: gpt-6.3-astra
- **Artifact**: `Features/2/reviews/task-2-attempt-2-review-0-harness.md` (local path shortened)
- **Issues Found**: 12
- **Verdict**: ISSUES_FOUND

## Evidence Checklist
- [x] Compared the extraction contract and model adapter with `openspec\changes\m1-receipt-ledger-requirements\specs\receipt-extraction\spec.md` and `openspec\changes\m2-format-repair\specs\receipt-extraction\spec.md`.
- [x] Traced decimal calculations, tolerance boundaries, missing operands, retry hints and attempt budgets through `services\ai\arithmetic.py` and `services\ai\extraction.py` against sections 1-3 of `docs\m2-retry-fallback-policy-v2.md`.
- [x] Compared the five posting gates in `services\ai\gates.py` with the auto-post-decision specification and the cases in `tests\test_ai_pipeline.py`.
- [x] Inspected OCR parsing, independent execution and failure handling in `services\ai\ocr.py`, `services\ai\extraction.py` and `tests\test_ai_ocr.py` against ADR-0004.
- [x] Compared normalization, matched spend, tie-breaking and category fallback with `openspec\changes\m1-receipt-ledger-requirements\specs\expense-categorization\spec.md` and ADR-0003.
- [x] Reviewed the supplied validation evidence: 39 passing offline AI tests and no reported type-check errors. This review used static inspection only.

## Issues

### Issue 1: Negative model discounts pass validation and increase the total
- **Severity**: High
- **File**: `services\ai\contracts.py`
- **Line(s)**: 21, 25-29, 65
- **Description**: The model decimal pattern accepts `"-10"` for `discount`. The extraction instructions in `services\ai\signatures_v2.py:19` require a positive discount.
- **Risk**: With line totals of `100` and a discount of `-10`, `services\ai\arithmetic.py:84` calculates `110`. A reported total of `110` passes arithmetic. The pipeline auto-posts this incorrect discount when the remaining gates permit posting.
- **Suggested Fix**: Reject negative model discounts during validation. Send the field error through format repair. Add a regression case with a negative discount and a matching inflated total.

### Issue 2: Invalid posting settings change the posting decision
- **Severity**: High
- **File**: `services\ai\gates.py`
- **Line(s)**: 18-27, 82, 91-95
- **Description**: `PostingSettings` validates the currency and threshold but not the promotion switch or evaluation zone. The constructor accepts `retry_promotion_enabled="false"`. Python treats this nonempty string as true. The constructor also accepts `evaluation_zone=None`. In that case, `astimezone()` uses the host time zone.
- **Risk**: A text configuration value of `"false"` permits auto-posting after an arithmetic retry. A missing evaluation zone also gives different date decisions on hosts with different local zones.
- **Suggested Fix**: Require a Boolean promotion switch and a valid evaluation zone at construction. Reject invalid settings before extraction. Add cases for `"false"`, `None` and an explicitly enabled promotion switch.

### Issue 3: An unexpected provider response aborts the pipeline
- **Severity**: Medium
- **File**: `services\ai\vlm.py`
- **Line(s)**: 133-137, 166-178
- **Description**: `_complete_once()` raises `TypeError` when LiteLLM returns an object other than `ModelResponse`. `_request()` does not handle this error. The exception leaves the adapter without a `ModelReading`.
- **Risk**: Extraction produces no review decision. During categorization, the exception prevents `services\ai\pipeline.py:44-48` from returning an existing posting decision. This violates the nonblocking category fallback requirement.
- **Suggested Fix**: Convert the detected response-type failure into a typed adapter failure. Return `UNCATEGORIZED` for the category path. Preserve the extraction failure decision. Test both paths with an invalid provider response object.

### Issue 4: Format repair replaces transport failures with validation failures
- **Severity**: Medium
- **File**: `services\ai\extraction.py`
- **Line(s)**: 131-149
- **Description**: `read_and_repair()` replaces every failed repair with `VALIDATION_FAILED`. For example, an invalid initial response followed by two repair timeouts produces `validation_failed`. The repair returned no response to validate.
- **Risk**: The decision reports a schema failure instead of the exhausted model call. The same conversion hides provider refusals and configuration failures. Section 1 of the v2 policy assigns `extraction_failed` to these call failures.
- **Suggested Fix**: Preserve the repair failure reason. Use `validation_failed` for invalid or truncated repair output. Keep the last valid extraction when this failure occurs during an arithmetic retry. Add separate cases for an invalid repair and an exhausted repair call.

### Issue 5: OCR discards totals with an attached currency code
- **Severity**: Medium
- **File**: `services\ai\ocr.py`
- **Line(s)**: 18, 26-39
- **Description**: `_CURRENCY` requires a word boundary after an ISO currency code. The letter `R` and the digit `8` in `IDR85.000` are both word characters. The expression does not remove the code. `_INTEGER` then rejects the value.
- **Risk**: `Total: IDR85.000` produces no OCR total. With no OCR date, the agreement gate becomes not applicable. An incorrect but arithmetically consistent VLM total then escapes the independent comparison.
- **Suggested Fix**: Accept a numeric value immediately after a recognized currency code. Retain full validation of the remaining amount. Add cases for `IDR85.000` and `USD1,234.50`.

### Issue 6: OCR treats unrelated dates as transaction dates
- **Severity**: Medium
- **File**: `services\ai\ocr.py`
- **Line(s)**: 59-80
- **Description**: `_date()` collects every valid numeric date without checking its label. It accepts `Coupon expires: 2027-01-31` as the receipt date. If the text also contains `Transaction date: 2026-12-26`, it discards both dates.
- **Risk**: An expiration date creates a false disagreement. A second unrelated date also removes a valid independent transaction-date check.
- **Suggested Fix**: Recognize explicit transaction-date labels. Exclude dates with unrelated labels, such as expiration dates. Retain the ambiguous-result rule for competing transaction dates. Test both examples.

### Issue 7: OCR interprets every three-digit fraction as a thousands group
- **Severity**: Medium
- **File**: `services\ai\ocr.py`
- **Line(s)**: 18-19, 26-39
- **Description**: `_amount()` recognizes only one or two fractional digits. It parses `1.234` as `1234` through `_INTEGER`. This also occurs when the OCR text identifies KWD, which uses three fractional digits.
- **Risk**: A receipt with `Currency: KWD` and `Total: 1.234` produces an OCR amount one thousand times the printed amount. The agreement gate rejects a correct extraction.
- **Suggested Fix**: Use independently printed currency and separator information to distinguish fractions from grouping. Return no amount when the notation remains ambiguous. Test a three-decimal currency and the existing IDR grouping case.

### Issue 8: Attached quantity markers prevent map matches
- **Severity**: Medium
- **File**: `services\ai\categorization.py`
- **Line(s)**: 13-14, 27-30, 48-50, 65-68
- **Description**: `_QUANTITY_MARKER` requires nonword boundaries around the complete marker. It does not remove the quantity in `2×LATTE` or `LATTE×2`. The punctuation step produces `2 latte` or `latte 2` instead of `latte`.
- **Risk**: A known item misses the Item Category Map. The pipeline sends its name to the text model and requires category confirmation unnecessarily.
- **Suggested Fix**: Remove unambiguous quantity markers attached to the start or end of an item name. Preserve product identifiers. Add map-hit cases for both examples and assert that the classifier receives no call.

### Issue 9: OCR ignores conflicting totals with equivalent labels
- **Severity**: Low
- **File**: `services\ai\ocr.py`
- **Line(s)**: 42-56
- **Description**: `_total()` separates `Total` from all other recognized labels. `labeled or generic` discards the generic candidates whenever a labeled candidate exists. For `Total: 85000` and `Total Amount: 88000`, the function returns `88000`.
- **Risk**: Two conflicting statements of the same total produce a definite OCR value. This creates false agreement or disagreement. The conflict test in `tests\test_ai_ocr.py:24-31` covers only identical labels.
- **Suggested Fix**: Group equivalent total labels at the same priority. Reject conflicting values at that priority. Add a mixed-label conflict case.

### Issue 10: An invalid category mapping triggers an external model call
- **Severity**: Low
- **File**: `services\ai\categorization.py`
- **Line(s)**: 48-56, 64-72
- **Description**: The code catches `ValueError` from `ExpenseCategory(mapped)` and treats the entry as a missing key. For a runtime map containing `{"latte": "Travel"}`, the lookup finds `latte`, but the pipeline calls the classifier.
- **Risk**: An invalid map entry silently changes a local lookup into an external request. The result also hides the map configuration error.
- **Suggested Fix**: Distinguish invalid mappings from absent keys. Report the invalid mapping without sending receipt text. Use valid matches when available. Otherwise, return `UNCATEGORIZED` for this configuration failure.

### Issue 11: Unknown-model errors outside HTTP 404 lose their configuration diagnosis
- **Severity**: Low
- **File**: `services\ai\vlm.py`
- **Line(s)**: 117-130
- **Description**: `_provider_failure()` identifies configuration faults only through HTTP status 401, 403 or 404. An HTTP 400 response with the provider error code `model_not_found` receives the generic message `Model call failed (HTTP 400)`.
- **Risk**: The pipeline loses the specific configuration cause. Section 1 of the v2 policy explicitly identifies an unknown model as a configuration fault.
- **Suggested Fix**: Recognize structured unknown-model error codes in addition to HTTP status. Report the configuration fault without copying provider response text. Keep the failure nonretryable. Add an HTTP 400 unknown-model case.

### Issue 12: Broad import handling hides adapter regressions in the tests
- **Severity**: Low
- **File**: `tests\test_ai_extraction.py`, `tests\test_ai_pipeline.py`
- **Line(s)**: 19-22 and 147; 23-26 and 179
- **Description**: Both test modules catch every `ImportError` from `services.ai.vlm`. An incorrect application import or an incompatible SDK symbol sets the adapter to `None`. The skip decorators then disable the adapter tests.
- **Risk**: A broken adapter installation produces skipped tests instead of an import failure. This affects five extraction adapter tests and two category adapter tests.
- **Suggested Fix**: Skip only when the optional DSPy dependency is absent. Import the application adapters outside that exception handler. Let other import errors fail test discovery.

## Resolution Log
The driver resolved all 12 findings and ran the offline AI suite. All 49 tests passed. Pyright reported no errors. The verdict above describes the original snapshot.

### Issue 1
- **Status**: Resolved
- **What changed**: The extraction contract rejects negative discounts and identifies the field in the repair hint.
- **Why**: Enforce the discount sign before arithmetic evaluation.
- **How verified**: `test_negative_discount_cannot_make_an_inflated_total_pass`.

### Issue 2
- **Status**: Resolved
- **What changed**: Posting settings require a Boolean promotion switch and an IANA time zone.
- **Why**: Require explicit promotion and deterministic date evaluation.
- **How verified**: `test_invalid_settings_cannot_enable_promotion_or_select_host_zone` and `test_checks_final_retry_against_ocr_before_allowing_promotion`.

### Issue 3
- **Status**: Resolved
- **What changed**: The adapters return a typed failure for an unexpected provider response type.
- **Why**: Preserve typed failure handling and nonblocking categorization.
- **How verified**: Tests pass an unexpected gateway object to both adapters.

### Issue 4
- **Status**: Resolved
- **What changed**: Format repair preserves the failure reason from the repair call.
- **Why**: Distinguish transport failures from invalid model output.
- **How verified**: Tests cover repair timeouts and invalid repair output.

### Issue 5
- **Status**: Resolved
- **What changed**: OCR accepts a valid currency prefix without a space before the amount.
- **Why**: Retain independent comparisons for attached currency codes.
- **How verified**: `test_reads_attached_currency_codes_and_currency_specific_precision`.

### Issue 6
- **Status**: Resolved
- **What changed**: OCR prefers explicit transaction date labels and excludes known expiration labels.
- **Why**: Compare the transaction date rather than unrelated dates.
- **How verified**: `test_expiration_date_is_not_a_transaction_date`.

### Issue 7
- **Status**: Resolved
- **What changed**: OCR uses the printed currency's minor unit and leaves an ambiguous amount absent when no currency resolves it.
- **Why**: Preserve the printed monetary scale.
- **How verified**: The OCR tests cover KWD decimals, IDR grouping, and an ambiguous amount.

### Issue 8
- **Status**: Resolved
- **What changed**: Item normalization removes attached leading quantities and trailing multiplication signs with quantities.
- **Why**: Preserve map-first categorization for compact quantity markers.
- **How verified**: `test_attached_quantities_still_use_the_map`.

### Issue 9
- **Status**: Resolved
- **What changed**: OCR compares all recognized final-total labels together.
- **Why**: Avoid selecting an amount from conflicting equivalent labels.
- **How verified**: `test_does_not_guess_a_total_or_date_when_candidates_conflict`.

### Issue 10
- **Status**: Resolved
- **What changed**: Invalid map entries raise a warning. Valid matches still win. If none remain, the category stays `UNCATEGORIZED` without a model call.
- **Why**: Separate invalid map configuration from genuine lookup misses.
- **How verified**: `test_invalid_mapping_does_not_send_item_names_to_a_model`.

### Issue 11
- **Status**: Resolved
- **What changed**: The adapter recognizes structured unknown-model codes without copying provider error text.
- **Why**: Retain the configuration fault diagnosis.
- **How verified**: `test_structured_unknown_model_error_is_not_retried`.

### Issue 12
- **Status**: Resolved
- **What changed**: Adapter tests skip only when the optional DSPy package is absent.
- **Why**: Expose adapter import regressions during test discovery.
- **How verified**: The offline suite discovered and ran all adapter tests with DSPy installed.

## Driver Decision

{
  "tier": "Low",
  "source": "Low default; no human or repository tier override. Public course project checklist gives local task ID 2.",
  "changeSize": "Fourteen files across the AI pipeline, its tests, and usage documentation.",
  "cyclomaticComplexity": "Multiple bounded retry paths, concurrent OCR, independent posting gates, and category fallback.",
  "rationale": "One comprehensive read-only reviewer for the scoped Task 2 commit. Preserve the verified 39-test result and review exact staged changes.",
  "primaryModel": "Parent session uses Auto; exact primary identity not independently verified.",
  "reviewers": [
    "gpt-6.3-astra"
  ],
  "reasoning": "GPT-6.3 Astra: high, xhigh, max in the current catalog and CLI, select max.",
  "modelAccess": "Authenticated GitHub Copilot CLI to github.com, with the Microsoft managed account corroborated by active GitHub CLI identity. Use only the GitHub Copilot route, not a direct vendor API. Scope is the secret-checked code diff of the public ReceiptLens course project and its public project requirements. Do not retrieve secrets, account data, other repositories, or receipt data.",
  "overrideSource": "None. OpenAI model selection guide ranks GPT-6.3 Astra first for software engineering: https://developers.openai.com/api/docs/guides/model-selection"
}
