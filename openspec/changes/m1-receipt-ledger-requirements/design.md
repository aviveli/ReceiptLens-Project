# Design

## Context

This is a new system with no existing code. See proposal.md for the motivation and scope. The course constraints that shape this design:

- a Python backend and a Next.js frontend
- an OpenAPI contract
- `docker compose up` starts the whole system
- AI components are typed and validated at the model boundary
- the domain core must not depend on any LLM SDK
- switching the model provider is a configuration change recorded in an ADR
- model calls are traced (tokens, cost, latency)

The dataset is CORD v2, split 800/100/100. Its receipt IDs and merchant names are masked (ADR-0001, ADR-0002).

## Goals / Non-Goals

**Goals:**
- Keep the domain core (gates, categorization rules, ledger) deterministic and free of LLM dependencies, so it can be unit-tested without models.
- Make every auto-post decision reproducible from stored inputs.
- Make the M1 measures computable from stored data: auto-post precision and rate, retry acceptance, and the share of categories by source.

**Non-Goals:**
- Multiple users, authentication, and sharing. M1 assumes a single user.
- Converting between currencies.
- CLI and MCP interfaces (M3). Prompt-injection hardening beyond treating content as data (M4).
- Choosing a specific VLM or LLM vendor. That goes in its own ADR.

## Decisions

### 1. Pipeline shape: upload → store → queue → worker → gates → ledger or review

```
 API upload --> object store (image) --> job queue --> extraction worker
                                                        |-- VLM extract (+ retries)
                                                        |-- OCR baseline (second reader)
                                                        v
                                         gate evaluator (pure function)
                                           |                     |
                                       auto-post               review queue
                                           v                     v
                                      ledger events <---- human approve/edit
                                           |
                                       categorizer (item table -> LLM fallback)
```

- **Why:** this follows the course's P1 architecture. The queue makes uploads non-blocking and lets retries run without holding an HTTP request open.
- **Alternative:** synchronous extraction inside the request. It is simpler, but latency and retries would block the client.

### 2. Ports and adapters around models

The domain core defines interfaces: `ReceiptExtractor`, `CategoryClassifier` and `BaselineReader`. Adapters implement them, for example a VLM adapter, an LLM adapter and a Tesseract adapter, and configuration selects the adapter.

- **Why:** this satisfies the rule that the core has no LLM SDK, makes switching provider a configuration change, and lets tests use fake adapters.
- **Alternative:** calling the SDKs directly. Rejected, because it breaks the course rule and makes tests depend on a model.

### 3. Validation at the model boundary with Pydantic

Raw VLM and LLM output is parsed into Pydantic models. Amounts are parsed into `Decimal` with locale-aware handling of separators. The category output is restricted to an enum generated from the versioned category list.

- **Why:** the specs require that invalid output never reaches the core, and `Decimal` avoids rounding errors that would break the arithmetic gate.
- **Alternative:** floats with tolerance. Rejected, because floating-point error would make arithmetic failures ambiguous.

### 4. The gate evaluator is a pure function

`evaluate(extraction, baseline, user_settings, retry_count, promotion_enabled, upload_time) -> Decision(gates, outcome)`

The function has no I/O, and its inputs and result are stored with the receipt.

- **Why:** the specs require the same input to give the same decision, and auditors need to replay a decision. A pure function makes both straightforward and easy to property-test.

### 5. Retry prompt states the violated constraint

On an arithmetic failure, the worker re-prompts with the image plus a short statement of the constraint and both sides of the mismatch. The maximum number of retries is configurable. The result never auto-posts unless promotion is enabled (see the specs).

- **Why:** this is the course hook. The comparison with blind and hint-only retries is deferred to the M2 eval harness (see the proposal's scope decisions).

### 6. Second reader runs in parallel with the VLM

Tesseract plus regex for the total and the date. Values are compared after the same normalization the VLM output goes through.

- **Why:** an independent signal at no token cost. A missing value counts as not applicable, so faded receipts don't collapse the auto-post rate.
- **Alternative:** using the second reader only offline, as the baseline. This was rejected by the team. See [ADR-0004](../../../docs/adr/0004-second-reader-as-auto-post-signal.md) for the alternatives and the missing-value trade-off.

### 7. Event-sourced ledger in Postgres

The ledger is an append-only `ledger_events` table with the event types `posted` and `reversed`. Balances come from projections that can be rebuilt from the events. Review and categorization state are ordinary tables.

- **Why:** the course requires an event-sourced, auditable ledger. Postgres is enough at this scale and runs in docker compose.
- **Alternative:** a dedicated event store. It adds operational cost with no benefit at this scale.

### 8. Categorization tables

- `item_category_map(normalized_name, category, source, created_at)`.
- Normalization: lowercase; strip punctuation, size and quantity markers such as `(L)` and `2x`; collapse whitespace.
- Spend weighting sums the line totals of matched items for each category.
- Ties are broken by the earlier position in the category list. This keeps the result deterministic.

### 9. Draft values (M1 draft thresholds)

These are configuration defaults. They are calibrated on the dev split in M2 and fixed before the test set is unsealed.

| Setting | Draft value | Note |
|---------|-------------|------|
| Maximum retries | 2 | Bounded token cost per receipt |
| Arithmetic tolerance | 0, exact | Revisit if dev data shows printed rounding |
| Default base currency | IDR | Users can change it; CORD receipts are Indonesian |
| Default auto-post amount threshold | 500,000 IDR | Users can change it |
| Retry promotion threshold | 90% approved unchanged | Team decision |
| Minimum reviewed retries before promotion | 100 | Avoids promoting on a tiny sample |
| Target auto-post precision | ≥ 98% | Share of auto-posted receipts whose posted fields all match the ground truth |
| Target auto-post rate | ≥ 60% | Share of receipts auto-posted |
| Target total exact match | ≥ 90% | Final extraction, CORD test split |
| Target field-level F1 | ≥ 85% | Final extraction, CORD test split |
| Maximum average model cost | ≤ $0.01 per receipt | Includes retries and the LLM category fallback |
| Target latency | p95 ≤ 30 s | From upload to final route (auto-posted or in the review queue) |
| Category list (v1) | Food & Dining, Groceries, Transport, Shopping, Health, Entertainment, Bills & Utilities, Other | Independent of the dataset |

### 10. Tracing

Every model call is wrapped in an OpenTelemetry span carrying the model, token counts, cost, latency and the retry index. Token totals per receipt are stored to measure retry cost.

## Risks / Trade-offs

- **[Retry fudging]** The re-prompted VLM may change numbers just to make the sum close. → Retry results go to review until promotion is enabled, and the reviewer sees both extractions side by side.
- **[CORD categories are skewed]** Most CORD receipts are food. → The category list is independent of the dataset, and categorization is evaluated as a secondary metric. A richer dataset comes later.
- **[Cold item table]** At first most receipts fall back to the LLM. → The share by source is reported, and the trend shows whether the table is learning (ADR-0003 fallback plan).
- **[Weak second reader]** Tesseract often fails on CORD photos. → Not finding a value never blocks, so only real disagreements reduce the auto-post rate.
- **[The amount gate excludes other currencies]** Receipts in a foreign currency always go to review. → Accepted for M1. Currency conversion is out of scope.
- **[Strict tolerance]** Rounding printed on receipts could fail the exact arithmetic check. → The tolerance is configurable and calibrated on the dev split.

## Open Questions

- The criteria for when the item-table approach counts as failed (ADR-0003). This doesn't change the specs. It only triggers a switch of adapter.
- Which VLM and LLM vendors to use. This will be its own ADR and is a configuration choice.
