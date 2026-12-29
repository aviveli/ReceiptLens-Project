# M2 First Versions

M2 deliverable 8. The team wrote the first versions without agent help and committed them before the agent critique.

## First versions

| Artifact | File | Commit |
|---|---|---|
| (a) Main DSPy signatures | [`services/ai/signatures.py`](../services/ai/signatures.py) | `90c8d17` |
| (b) Retry and fallback policy | [`docs/m2-retry-fallback-policy.md`](m2-retry-fallback-policy.md) | `6b70139` |

Both files stay unchanged. The revised versions are separate files.

## Agent critique

- Prompts from the handout: *Critique my first version*; *What must I know before I decide?*
- Session log: [`history/2026-12-27-aviv-m2-critique.md`](../history/2026-12-27-aviv-m2-critique.md) (GitHub Copilot CLI, session `3dcd6615-338e-4d3b-a2cc-cb4c866e1f9a`)
- Critique with numbered findings: [`docs/m2-signatures-policy-critique.md`](m2-signatures-policy-critique.md)

## What we changed

The team read the critique and accepted all findings, S1–S11 for the signatures and P1–P13 for the policy.

| Artifact | Revised version | Main changes |
|---|---|---|
| Signatures | [`services/ai/signatures_v2.py`](../services/ai/signatures_v2.py) | Typed outputs (`ReceiptExtraction`, `ExpenseCategory`) instead of `str` (S1, S10). A new `ArithmeticRetrySignature` (S2) and, after decision 2, a `FormatRepairSignature`. Explicit rules for thousands separators, the total, the discount sign, receipt text as data, currency, derived values and ambiguous dates (S3–S9). A majority rule for mixed receipts (S11). |
| Policy | [`docs/m2-retry-fallback-policy-v2.md`](m2-retry-fallback-policy-v2.md) | Required DSPy settings that remove hidden calls (P1). A time and cost budget (P2). Defined behavior for failures during a retry, for missing values, for unchanged retries and for restarts (P4–P7). Separate OCR errors (P8). A wider injection statement (P9). New failure modes (P10–P12). |
| Tests | [`services/ai/tests/test_ai_signatures_v2.py`](../services/ai/tests/test_ai_signatures_v2.py) | Stub-LM tests for typed parsing, JSON-number amounts and categories outside the list. |
| Spec | [`m2-format-repair`](../openspec/changes/m2-format-repair/proposal.md) | The one M1 requirement that decision 2 changes. |

## What we rejected

None.

## Decisions

Accepting the critique left six choices open. The team decided items 1, 2, 4 and 5. For items 3 and 6, the team asked the agent to propose values. The team then asked to keep the M1 behavior wherever it was already reasonable, so only decision 2 changes an M1 spec ([`m2-format-repair`](../openspec/changes/m2-format-repair/proposal.md)). The agent had also proposed a cost cap for each receipt and new output values for OCR errors; the team dropped both because the M1 limits already bound the cost and the M1 "not found" rule already covers OCR errors.

| # | Question | Decision | By |
|---|---|---|---|
| 1 | Who normalizes numbers such as `85.000` (S3)? | The model. The model-selection run used a prompt that copied printed formatting, so check its scores again on `dev`. | Team |
| 2 | A repair for validation failures? | Yes: one format repair for each processing attempt, with field paths and error messages only. It is not a retry and has its own `repair_count`. | Team |
| 3 | Timeouts, wait and cost cap? | Extraction 20 s, category 10 s, OCR 15 s; wait 2 s (429: `Retry-After` up to 10 s); `max_tokens` 4096; lease 300 s. No cost cap: the M1 limits already bound the calls for each receipt. | Agent proposal, at the team's request |
| 4 | A restart continues or starts again? | Starts again from the first extraction call, with new retry and repair budgets. | Team |
| 5 | List all broken checks or one? | All, each with both sides and the tolerance. | Team |
| 6 | Output values for the new modes? | No new values. Every mode maps to an existing M1 value. OCR errors and configuration faults are also logged and counted. | Agent proposal, narrowed by the team |

The full table of degradation modes is in [`m2-retry-fallback-policy-v2.md`](m2-retry-fallback-policy-v2.md#degradation-modes-and-their-output-values).