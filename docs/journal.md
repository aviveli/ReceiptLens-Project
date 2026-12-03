# Team Journal: ReceiptLens

### 2026-12-03 — M1 requirements exploration: auto-post rules and AI scope

| Field   | Value                     |
|---------|---------------------------|
| Date    | 2026-12-03                |
| Start   | TBD                       |
| End     | TBD                       |
| Members | TBD (absent: TBD)         |
| Type    | meeting (with AI agent)   |

**Planned**
- Agree on the product scope and on where AI is used and where it is not
- Brainstorm the signals for the auto-post decision
- Decide on the categorization approach and on how far to depart from the baseline

**Achieved**
- [x] Scope: track spending (personal or work) on a web app (Python + Next.js, as the course suggests)
- [x] AI only in extraction (VLM) and in categorization (LLM fallback). Everything else is deterministic
- [x] Auto-post gates chosen: arithmetic closure, field completeness, no future date, and an amount below the user's threshold (system default that each user can change)
- [x] Categorization: we first chose a merchant table lookup, but dropped it because merchant is not used. Replaced by an item-name table with an LLM fallback, and LLM-only as the backup plan: [ADR-0003](adr/0003-categorization-item-table-with-llm-fallback.md)
- [x] Merchant not used: [ADR-0002](adr/0002-merchant-not-used.md)
- [x] Baseline kept as the course prescribes (Tesseract + regex)
- [x] Duplicate detection excluded from the auto-post rules: [ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md)
- [x] Merchant is not used as a field. CORD masks it, so we can't rely on it
- [x] Second reader adopted as an auto-post signal. The baseline OCR reads the total and date independently. If they disagree with the VLM, the receipt goes to review. If the OCR finds nothing, posting is not blocked
- [x] Retry-acceptance threshold set to 90%

**Blockers / Decisions**
- Decision: no silent fixes. Anything uncertain goes to a human.
- Decision: the retry follows the course hook. On an arithmetic failure, the VLM is re-prompted with the violated constraint, up to N times.
- Decision: a result that passes only after a retry goes to **review**, not auto-post. We track how many retries succeed and what share of retry results the reviewer accepts unchanged. Once that share reaches 90%, retry results that pass switch to auto-post. The switch will be recorded in an ADR.
- Parked for later (M2 eval harness): compare retry strategies. None, blind retry, a hint retry that names the fields without giving numbers, and an informed retry (the course hook). Measure for each: share fixed correctly, share "fixed" wrongly (numbers fudged to make the sum pass), and tokens spent.
- Parked for later: duplicate detection, once we have enough of our own receipts with unmasked IDs and merchant names.
- Out of scope for now: self-consistency (two VLM runs), merchant history and trust, the prompt-injection signal (deferred to M4), and personal vs. work.
- Decision: merchant is not used. The required fields for the completeness gate are date, total and line items.
- Decision: the auto-post gates are now arithmetic closure, field completeness, no future date, the amount threshold, and agreement with the second reader.
- Decision: categorization uses an item-name table first. The receipt's category is the one with the largest share of spend. The LLM is called only when no item matches, and the table learns from human confirmations. If this fails, we switch to LLM-only.

**Next**

| Task | Owner | Target date |
|------|-------|-------------|
| Define when the item-table approach counts as failed (ADR-0003) | TBD | TBD |
| Define the fixed list of expense categories | TBD | TBD |
| Draft the M1 thresholds for auto-post precision and auto-post rate | TBD | TBD |
| Start the OpenSpec requirements, glossary and verifiability.md | TBD | TBD |
