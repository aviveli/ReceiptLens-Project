# ADR-0006: Use a low-cost hosted vision model through a provider gateway

- **Status:** Accepted. The exact model is pending the selection run below.
- **Date:** 2026-12-23
- **Milestone:** M1 correction (feedback F4)

## Context

ReceiptLens sends each receipt image to a vision-language model (VLM) and receives structured fields. The categorization fallback sends item names to a text model. The course requires that a configuration change can switch the provider or model.

The model choice controls cost and latency for each receipt:

- One extraction call uses about 3,000 input tokens (image and prompt) and 600 output tokens (JSON fields). These are estimates. The selection run measures the real values.
- A receipt can use up to 3 extraction calls: the first attempt and up to 2 arithmetic retries ([design](../../openspec/changes/m1-receipt-ledger-requirements/design.md), section 9).
- The retry experiment compares extraction quality with the cost of extra calls. A high cost for each call reduces the value of a retry.

Estimated cost, from public price trackers checked on 2026-12-23. Confirm prices on the provider pages before you record final costs.

| Model tier | Price for each million tokens (input / output) | One call | Worst case for one receipt (3 calls) | 1,000 receipts, worst case |
| --- | --- | ---: | ---: | ---: |
| Low-cost (for example Gemini Flash-Lite, Claude Haiku 5.5, GPT-6 Luna) | about $0.10–0.50 / $0.40–2.00 | about $0.0005–0.003 | about $0.0015–0.009 | about $1.50–9 |
| Top (for example Claude Fable 5.2, GPT-6.3 Astra) | about $8 / $40 | about $0.05 | about $0.15 | about $150 |

Options considered:

1. **Low-cost hosted VLM through a provider gateway:** use LiteLLM (DSPy uses it) or OpenRouter. A model name in configuration selects the model.
2. **Top hosted model:** usually more accurate on difficult receipts, but it costs about 25–100 times more for each call and usually responds more slowly.
3. **Two levels:** use a low-cost model first and a top model for retries or uncertain receipts. This mixes two variables in the retry experiment: the constraint in the prompt and the stronger model.
4. **Local open-weight VLM through Ollama (for example Qwen-VL):** no cost for each call and no data leaves the machine. The team laptop has a 4 GB GPU, which is too small for a strong VLM. CPU inference is slow. The Donut baseline, a smaller model, took a few minutes on CPU for 20 receipts.

## Decision

We use **option 1**:

1. The `ReceiptExtractor` and `CategoryClassifier` adapters call models through LiteLLM. The domain core imports no model SDK.
2. Configuration supplies the model identifier, for example `extraction_model` and `category_model`. A change of provider or model is a configuration change only.
3. The category fallback uses the same model as extraction, in text-only mode, unless the selection run shows a reason to separate them.
4. Each run records the exact model identifier and version that the provider returns. Telemetry records tokens, cost, and latency for each call.
5. A failed or timed-out call follows the existing rule: at most 2 attempts, then `extraction_failed`. There is no automatic failover to a different provider, because a silent model change makes evaluation results unclear.

The agent proposed option 1, and the team accepted it.

### Model selection run

Select the extraction model before the `m2-contract` tag and before the first full `dev` run:

1. Select 2 or 3 low-cost candidates that accept image input and support structured JSON output.
2. Run each candidate on the fixed 20-receipt dev slice from the [Donut baseline](../dataset.md): validation rows 0, 5, …, 95. Use the same prompt, with no retries.
3. For each candidate, measure:
   - exact total match (primary quality metric)
   - field micro-F1 with the Donut scorer
   - cost for each receipt
   - median and p95 latency for each call
   - schema validation failures
4. Select the candidate with the most exact total matches. If two candidates are within 1 receipt of each other, select the lower cost.
5. Record the selected model, the candidate results, and the date in this ADR.

A 20-receipt slice gives wide confidence intervals. Use it only to select a model, not to claim quality.

## Consequences

- **Positive:** The cost for each receipt stays at about 1 cent or less, even with 2 retries. This keeps the retry experiment and the M4 run on 1,000 receipts affordable.
- **Positive:** A model change does not change domain code, and tests use fake adapters.
- **Negative:** Receipt images go to a third-party provider. CORD images are public (CC BY 4.0). Real user receipts can contain personal data and need a data-handling review before production use.
- **Negative:** A low-cost model can make more reading errors than a top model. The gates and the review queue limit the effect on the ledger, but a lower auto-post rate is possible.
- **Negative:** Hosted models can change behind the same name. Recorded model versions make this visible, but they do not prevent it.

## Revisit when

- The selected model gets fewer exact total matches than the Tesseract baseline on the same dev receipts.
- Measured cost for each receipt or p95 latency exceeds the limits in the threshold contract.
- The provider retires or changes the selected model version.
- The project starts to process real personal receipts.

In these cases, run the selection again with new candidates, including a top model (option 2) or two levels (option 3). Record the change in a new ADR.
