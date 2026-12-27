# M2 First Versions

M2 deliverable 8. The team wrote the first versions without agent help and committed them before the agent critique.

## First versions

| Artifact | File | Commit |
|---|---|---|
| (a) Main DSPy signatures | [`services/ai/signatures.py`](../services/ai/signatures.py) | `90c8d17` |
| (b) Retry and fallback policy | [`docs/m2-retry-fallback-policy.md`](m2-retry-fallback-policy.md) | `51a4af8` |

Both files stay unchanged. The revised versions are separate files.

## Agent critique

- Prompts from the handout: *Critique my first version*; *What must I know before I decide?*
- Session log: [`history/2026-12-27-aviv-m2-critique.md`](../history/2026-12-27-aviv-m2-critique.md) (GitHub Copilot CLI, session `3dcd6615-338e-4d3b-a2cc-cb4c866e1f9a`)
- Critique with numbered findings: [`docs/m2-signatures-policy-critique.md`](m2-signatures-policy-critique.md)

## What we changed

The team read the critique and accepted all findings, S1–S11 for the signatures and P1–P13 for the policy.

| Artifact | Revised version | Main changes |
|---|---|---|
| Signatures | [`services/ai/signatures_v2.py`](../services/ai/signatures_v2.py) | Typed outputs (`ReceiptExtraction`, `ExpenseCategory`) instead of `str` (S1, S10). A new `ArithmeticRetrySignature` (S2). Explicit rules for thousands separators, the total, the discount sign, receipt text as data, currency, derived values and ambiguous dates (S3–S9). A majority rule for mixed receipts (S11). |
| Policy | [`docs/m2-retry-fallback-policy-v2.md`](m2-retry-fallback-policy-v2.md) | Required DSPy settings that remove hidden calls (P1). A time and cost budget (P2). Defined behavior for failures during a retry, for missing values, for unchanged retries and for restarts (P4–P7). Separate OCR errors (P8). A wider injection statement (P9). New failure modes (P10–P12). |
| Tests | [`tests/test_ai_signatures_v2.py`](../tests/test_ai_signatures_v2.py) | Stub-LM tests for typed parsing, JSON-number amounts and categories outside the list. |

## What we rejected

None.

## Still open

Accepting the critique does not settle the items marked **TEAM DECISION** in the v2 files. Each of them keeps the M1 spec behavior until the team decides and records the decision:

1. Who normalizes numbers: the model or deterministic code (S3).
2. A repair attempt for validation failures (policy section 2).
3. The call timeout, the wait time and the cost cap for each receipt (policy limits).
4. Whether a restart continues or starts the retry budget again (policy section 4).
5. Whether the retry prompt lists all broken checks or one (policy section 3).
6. Output-type values for the new degradation modes (policy "Open decisions").
