# Proposal

## Why

People who track their spending, personal or work, keep paper receipts but rarely turn them into reliable records. Typing them in by hand is slow, and automatic extraction makes mistakes that silently corrupt totals. ReceiptLens turns receipt photos into an **auditable expense ledger**. Every posted number either satisfies the receipt's own arithmetic or has been confirmed by a human. This change defines the M1 requirements: what the system does, where AI is used and where it is not, and when a receipt may be posted without a human.

## What Changes

- **Receipt extraction:** a user uploads a receipt image. A vision-language model (VLM) extracts structured data: date, currency, line items, subtotal, tax, service, discount and total. The output is validated against a schema.
- **Arithmetic retry (course hook):** when the receipt's arithmetic does not close, the VLM is re-prompted with the violated constraint, up to a bounded number of retries.
- **Second reader:** a non-AI OCR baseline (Tesseract + regex) independently reads the total and date. If it disagrees with the VLM, the receipt goes to review.
- **Auto-post decision:** deterministic gates decide whether a receipt is posted automatically or sent to review. The gates are arithmetic closure, field completeness, no future date, an amount below the user's threshold, and agreement with the second reader.
- **Review queue:** a human approves, corrects or rejects every receipt that is not auto-posted. A result that passes only after a retry is never auto-posted at first. It becomes eligible for auto-post only once reviewers accept at least 90% of such results unchanged.
- **Categorization:** a deterministic item-name table comes first. An LLM is used only when no item matches, and it must choose from a fixed list of categories. The table learns from human confirmations.
- **Ledger:** event-sourced postings that can be reversed and audited. Each posting records how it was decided and where its category came from.
- **Dataset:** CORD v2 is the dataset for developing and evaluating extraction. The category list does not depend on any dataset. Richer categorization data is a future extension.

### Scope decisions

- **In scope:** single-user expense tracking from receipt images, the auto-post / review workflow, categorization, and an auditable ledger.
- **Out of scope (for now):**
  - Duplicate detection ([ADR-0001](../../../docs/adr/0001-exclude-duplicate-detection-from-auto-post.md))
  - The merchant field ([ADR-0002](../../../docs/adr/0002-merchant-not-used.md))
  - Self-consistency checks (multiple VLM runs)
  - Merchant history or trust scores
  - Personal vs. work classification
  - Converting between currencies
- **Deferred:**
  - Detecting prompt injection printed on receipts (M4)
  - Comparing retry strategies (M2 eval harness)
  - The CLI and MCP agent interfaces (M3)

### User stories

The uploader, reviewer and auditor stories and their acceptance-criteria links to these capability requirements are in [docs/user-stories.md](../../../docs/user-stories.md).

### Where AI is used and where it is not

| Area | AI? | Notes |
|------|-----|-------|
| Field extraction from the image | **Yes (VLM)** | Output validated against a schema. Bounded retries on arithmetic failure |
| Category when the item table has no match | **Yes (LLM)** | Text only, never the image. Output restricted to the fixed category list |
| Second reader (total and date) | No | Tesseract + regex baseline |
| Arithmetic, completeness, date and amount gates | No | Deterministic code |
| Auto-post vs. review decision | No | Deterministic rule, never a confidence score from the model |
| Item-table categorization | No | Lookup plus spend weighting |
| Ledger posting, reversal and audit | No | Event-sourced |
| Currency and number normalization | No | Deterministic parsing |

## Capabilities

### New Capabilities
- `receipt-extraction`: accepting a receipt image, extracting validated structured fields with the VLM, the arithmetic retry loop, and the second reader.
- `auto-post-decision`: the deterministic gates that decide between auto-post and review, the user's amount threshold, and the rule that promotes retry results to auto-post.
- `review-queue`: how receipts that need a human are presented and resolved, and which outcomes are recorded.
- `expense-categorization`: assigning an expense category, first from the item table and then from the LLM fallback, and learning from confirmations.
- `expense-ledger`: event-sourced postings, reversals, and the audit trail.

### Modified Capabilities
- None. There are no existing specs.

## Impact

- **New system.** There is no existing code. The work introduces:
  - a Python backend with an OpenAPI contract
  - an object store and a job queue
  - a VLM provider and an LLM provider, each behind a configuration switch
  - Tesseract OCR
  - a Next.js review UI
- **Docs:** [ADR-0001](../../../docs/adr/0001-exclude-duplicate-detection-from-auto-post.md), [ADR-0002](../../../docs/adr/0002-merchant-not-used.md), [ADR-0003](../../../docs/adr/0003-categorization-item-table-with-llm-fallback.md) and [ADR-0004](../../../docs/adr/0004-second-reader-as-auto-post-signal.md). This work also feeds `docs/glossary.md`, `docs/verifiability.md` and [`docs/domain-model.md`](../../../docs/domain-model.md).
- **Data:** CORD v2 pinned to a fixed revision, keeping its 800/100/100 split. The current checksummed script fetches validation only; the broader fetch is planned ([dataset](../../../docs/dataset.md), [ADR-0005](../../../docs/adr/0005-dataset-fetch-instead-of-repo-snapshot.md)).
