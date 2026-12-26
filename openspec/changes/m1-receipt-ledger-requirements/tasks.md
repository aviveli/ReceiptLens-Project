# Tasks

## 1. M1 documentation and data

- [x] 1.1 Write ADR-0004 (second reader as an auto-post signal) in `docs/adr/` and verify that it is linked from proposal.md and design.md
- [ ] 1.2 Write an ADR for the stack (Python backend, Next.js review UI, Postgres) and verify that it follows the format of ADRs 0001–0003
- [ ] 1.3 Create `docs/glossary.md` in the course format, with Receipt, Line item, Extraction, Gate, Auto-post, Review, Retry, Second reader, Posting, Reversal, Category source and Item Category Map. Verify the entries are alphabetical and each has a code name
- [ ] 1.4 Create `docs/verifiability.md` with each spec requirement's claim and validation method (unit test, eval metric or manual check). Verify that every `### Requirement` in the five specs has a row
- [ ] 1.5 Snapshot CORD v2 with its fixed 800/100/100 split and record its checksum. Verify the split counts and that the test split is sealed (not read by any dev script)

## 2. Project scaffolding

- [ ] 2.1 Create the monorepo layout (`services/api`, `apps/web`, `build/compose.yaml`) and verify that `docker compose up` starts the API, Postgres, the object store and the queue
- [ ] 2.2 Publish an OpenAPI skeleton for upload, receipt status, review and ledger endpoints. Verify that the generated spec loads in a validator

## 3. Domain core: extraction model and gates

- [ ] 3.1 Define the Pydantic extraction schema with `Decimal` amounts and locale-aware parsing. Verify with unit tests for absent fields and `85.000` → 85000
- [ ] 3.2 Implement the gate evaluator as a pure function (arithmetic, completeness, date, amount threshold, second reader, retry rule, promotion flag). Verify with unit tests covering each scenario in `auto-post-decision/spec.md`
- [ ] 3.3 Add a property test that evaluating the same input twice gives the same decision and gate list. Verify that it passes
- [ ] 3.4 Add a test that the domain core imports no LLM or VLM SDK. Verify that it fails when such an import is added

## 4. Extraction pipeline

- [ ] 4.1 Implement the upload endpoint (JPEG/PNG only, stores the original, returns `pending`). Verify with API tests for valid uploads and rejected PDFs
- [ ] 4.2 Implement the VLM adapter behind `ReceiptExtractor`, with schema validation and OpenTelemetry spans. Verify with a recorded-response test, including malformed output routed to review
- [ ] 4.3 Implement the arithmetic retry loop with a configurable maximum and the violated-constraint prompt. Verify with fake-adapter tests for retry success and an exhausted retry budget
- [ ] 4.4 Implement the Tesseract baseline adapter behind `BaselineReader` (total and date). Verify on 20 dev receipts that the results are stored, or marked as not found
- [ ] 4.5 Add a test that instruction-like text on a receipt doesn't change the decision. Verify with a fixture image

## 5. Categorization

- [ ] 5.1 Implement item-name normalization and the Item Category Map lookup with spend weighting and the tie-break rule. Verify with unit tests for the "latte vs. phone charger" and "LATTE  (L)" scenarios
- [ ] 5.2 Implement the LLM fallback adapter behind `CategoryClassifier` (item names only, enum output). Verify that an invalid output gives `UNCATEGORIZED` with source `none`
- [ ] 5.3 Implement learning from confirmations, with conflict reporting. Test new and conflicting mappings in the Item Category Map
- [ ] 5.4 Implement the report of category share by source. Verify the report on a fixture of 100 receipts

## 6. Ledger

- [ ] 6.1 Implement the append-only `ledger_events` table with posting provenance. Verify that a test of update or delete is refused
- [ ] 6.2 Implement reversal and correction events. Verify that the 85000 → 58000 correction scenario gives the right balance
- [ ] 6.3 Implement projections that can be rebuilt. Verify that rebuilding from events gives the same totals

## 7. Review queue

- [ ] 7.1 Implement the review API: list, approve, edit-and-approve (which must pass the arithmetic check), and reject, recording the outcome. Verify with API tests for each scenario in `review-queue/spec.md`
- [ ] 7.2 Build the Next.js review page: image side by side with the fields, failure reasons, and the first vs. retried extraction with changes highlighted. Verify manually on 5 dev receipts
- [ ] 7.3 Implement the retry acceptance report and the promotion eligibility flag. Verify the 92% and 85% scenarios

## 8. Integration check

- [ ] 8.1 Run the full pipeline on the 100-receipt dev split. Verify that every receipt ends up auto-posted or in review, and that the auto-post precision and rate are computed and recorded in `docs/verifiability.md`

## Workflow follow-up

- Export the AI session with `/export` into `history/` before the M1 submission.
- Archive the change after the team has reviewed the requirements.
