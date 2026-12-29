# ADR-0006: Use a low-cost hosted vision model through a provider gateway

- **Status:** Accepted. The selection run chose OpenAI `gpt-6-luna` for extraction. Two items are open: the [category fallback check](#category-fallback-check) and [instructor confirmation of the snapshot rule](#snapshot-pinning-for-m2).
- **Date:** 2026-12-23
- **Milestone:** M1 correction (feedback F4)

## Context

ReceiptLens sends each receipt image to a vision-language model (VLM) and receives structured fields. The categorization fallback sends item names to a text model. The course requires that a configuration change can switch the provider or model.

The model choice controls cost and latency for each receipt:

- Before the selection run, we estimated 3,000 input tokens and 600 output tokens per extraction call.
- The arithmetic retry budget permits one initial extraction and up to two retries. The [design](../../openspec/changes/m1-receipt-ledger-requirements/design.md) specifies a separate limit for failed calls.
- The retry experiment compares extraction quality with the cost of extra calls. A high cost for each call reduces the value of a retry.

The table shows planning estimates from public price trackers on 2026-12-23. It assumes the same token count for each call and excludes failed calls and category fallback.

| Model tier | Price for each million tokens (input / output) | One call | Three calls per receipt | 1,000 receipts at three calls each |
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
2. Set `extraction_model` to `openai/gpt-6-luna`. Use configuration to change the provider or model without a code change.
3. Use `openai/gpt-6-luna` as the candidate for `category_model`. Validate it on labeled text-only category cases before finalizing that setting.
4. Each run records the exact model identifier and version that the provider returns. Telemetry records tokens, cost, and latency for each call.
5. A failed or timed-out call follows the existing rule: at most 2 attempts, then `extraction_failed`. There is no automatic failover to a different provider, because a silent model change makes evaluation results unclear.

The agent proposed option 1, and the team accepted it.

### Model selection run

Select the extraction model before the `m2-contract` tag and before the first full `dev` run:

1. Select 2 or 3 candidates that accept image input and support structured JSON output. Include a low-cost candidate.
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

#### Run the candidate comparison

The default candidates are [Google Gemini 3.5 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite) (`gemini/gemini-3.5-flash-lite`), [OpenAI GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) (`openai/gpt-6-luna`), and [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) (`anthropic/claude-haiku-5-5`). Use only the public CORD validation images. The script sends the images, prompt, and schema, not the labels.

```powershell
$venv = Join-Path $env:LOCALAPPDATA 'ReceiptLens\model-selection-venv'
py -3.12 -m venv $venv
$py = Join-Path $venv 'Scripts\python.exe'
& $py -m pip install -r .\eval\model-selection\requirements.txt
& $py -m scripts.fetch_cord_v2
& $py -m scripts.compare_cord_models --models luna terra
# Set OPENAI_API_KEY in this PowerShell session before the live run.
$run = Get-Date -Format yyyy-MM-dd-HHmmss
& $py -m scripts.compare_cord_models --models luna terra --live --output ".\eval\runs\model-selection-openai-dev-$run\metrics.json"
```

The first comparison command verifies the dataset and lists the 20 rows without sending requests. The live command compares Luna with [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) and makes up to 40 calls. To compare the three default models, omit `--models`. Set `GEMINI_API_KEY`, `OPENAI_API_KEY`, and `ANTHROPIC_API_KEY` for that run. Do not put API keys in the repository.

The script normalizes grouping separators and the `Rp` or `IDR` prefix for exact total match. It uses Donut's exact path/value scorer for field micro-F1 on the shared item and amount fields. It excludes paths without a label on that receipt, so the score covers fewer fields than the published Donut metric. The script estimates cost from reported token usage at published standard rates. Latency measures the API call, not the full pipeline. The script does not recommend a model if a request fails or token usage is missing.

#### Selection results (2026-12-26)

The [OpenAI comparison](../../eval/runs/model-selection-openai-dev-2026-12-26/metrics.json) used the same 20 public CORD validation receipts for both models. Both models returned valid JSON for every receipt. Neither model had a request failure.

| LiteLLM model ID | Exact totals | Field micro-F1 | Mean estimated USD per receipt | Median API latency | p95 API latency |
| --- | ---: | ---: | ---: | ---: | ---: |
| `openai/gpt-6-luna` | 20/20 | 90.32% | $0.000637 | 4.69 s | 9.87 s |
| `openai/gpt-6.1-terra` | 20/20 | 95.05% | $0.005089 | 4.00 s | 7.47 s |

The selection rule chose `openai/gpt-6-luna` for extraction. Both models matched all 20 totals, and Luna cost about one eighth as much. Terra had higher field micro-F1 and lower API latency. The run compared models within OpenAI only. It did not measure auto-post precision or full pipeline latency.

**Selection record.** On 2026-12-26 (run started 17:08 UTC) the team ran [`scripts/compare_cord_models.py`](../../scripts/compare_cord_models.py) on the 20-receipt CORD validation slice (dataset SHA-256 `0d0f6dac…0c15`). The run requested `openai/gpt-6-luna` and `openai/gpt-6.1-terra`. The API returned the model IDs `gpt-6-luna` and `gpt-6.1-terra` on every one of the 20 responses for each model (`response_model` in the [run record](../../eval/runs/model-selection-openai-dev-2026-12-26/metrics.json)). Luna was selected over Terra because both read 20/20 totals exactly, the selection rule's primary metric, and Luna's mean estimated cost was about one eighth of Terra's (USD 0.000637 vs 0.005089 per receipt). The team accepted Terra's higher field micro-F1 (95.05% vs 90.32%) and lower latency as the price of that cost difference. The run date records *when* Luna was tested. It is not a snapshot ID, and it does not fix which model version a later request receives (see [Snapshot pinning](#snapshot-pinning-for-m2)).

#### Category fallback check

Status: **not run**. The [category fallback check](../../eval/category-fallback/README.md) has 20 text-only cases. Two members must label them independently before the run. The team sets the minimum number of correct cases in a journal prediction before the run. If Luna reaches that minimum, it stays as `category_model`. If not, run the same check on another model and record the choice here.

#### Snapshot pinning for M2

[Milestone 2](../../Instructions/Milestone_2.md), rule 4, requires "a dated snapshot ID, not an alias". On 2026-12-26 the provider pages showed these IDs:

| Model | Snapshot IDs on the provider page |
| --- | --- |
| [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | `gpt-6-luna` only |
| [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | `gpt-6.1-terra` only |
| [Gemini 3.5 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite) | Stable: `gemini-3.5-flash-lite` |
| [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) | `claude-haiku-5-5` |

The selection run requested `gpt-6-luna`, and the API returned `gpt-6-luna` for all 20 receipts. Thus `gpt-6-luna` does not meet the written rule. The low-cost candidates checked here have no dated ID either. A dated OpenAI ID exists for `gpt-5.4-nano-2026-03-17`, but OpenAI marks it deprecated.

Status: **waiting for instructor confirmation**. Send this question before the `m2-contract` tag:

> Our M2 extraction model is OpenAI `gpt-6-luna`. OpenAI publishes no dated snapshot for it, and the API returns `gpt-6-luna` as the model ID. Is that ID acceptable as pinned if every run records the returned model ID, the run date and the git SHA? Or must we use a model that has a dated snapshot ID?

If the instructor accepts the ID, record the answer and its date here. If not, select a model with a dated snapshot ID, run the selection again, and record the change in this ADR.

**Team decision (2026-12-29), until the instructor answers.** A snapshot ID is assigned by the provider, so the team cannot create one. Instead, the team pins the *behaviour* observed on the selection date:

1. The reference is the [2026-12-26 selection run](../../eval/runs/model-selection-openai-dev-2026-12-26/metrics.json): `gpt-6-luna`, 20/20 exact totals on the dev-slice.
2. Every harness run records the requested model, the model ID the API returns, the run date and the git SHA (`config.json` in the run folder).
3. Before the final `dev` run and before the single `test` run, the team re-runs the 20-receipt dev-slice. If total exact match falls below 20/20, or the returned model ID changes, the team treats it as possible model drift and records it in the improvement log before going on.

The contract names this pin as `gpt-6-luna (behaviour reference 2026-12-26)` ([eval/contract.yaml](../../eval/contract.yaml)). It does not claim a dated provider snapshot.

## Consequences

- **Positive:** Luna's mean estimated cost was USD 0.000637 for one extraction call. The full pipeline cost, including retries and category fallback, still needs measurement.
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
