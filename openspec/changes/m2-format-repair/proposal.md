# Proposal

## Why

M1 routes every invalid VLM response straight to review with `validation_failed`. After the M2 critique, the team decided to try one format repair first, because one cheap call can save a human review. See [`docs/m2-first-versions.md`](../../../docs/m2-first-versions.md#decisions), decision 2.

## What Changes

- A VLM response that fails validation gets one format repair: one more call with the image and the validation errors. Only if the repair also fails is the receipt routed to review with `validation_failed`.
- A format repair is not an arithmetic retry. It does not change `retry_count` and does not cause `passed_after_retry`.

All other M1 failure behavior is unchanged.

## Impact

- Spec: receipt-extraction, "Validate extraction output at the model boundary".
- Code: `FormatRepairSignature` in `services/ai/signatures_v2.py`.
- Archive order: archive `m1-receipt-ledger-requirements` first, because this change modifies one of its requirements.
