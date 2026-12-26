# Milestone 1 Ownership Map

This map assigns one interview owner to each part listed in the [interview instructions](../Instructions/milestone11_prep.md).
Each owner prepares to explain their assigned parts in depth.
Ownership here does not imply sole authorship of shared work.

## Ownership

| Part | Owner | Preparation focus |
|------|-------|-------------------|
| Requirements - Exploration | Aviv | Explain the receipt-tracking problem, CORD v2 constraints, and the choice of AI versus deterministic processing. |
| Requirements - Decomposition and scope | Gal | Explain the five capabilities, their boundaries, and the included, excluded, and deferred work. |
| Requirements - [M1 receipt ledger proposal](../openspec/changes/m1-receipt-ledger-requirements/proposal.md) | Ido | Explain the complete receipt workflow, capability relationships, arithmetic-retry hook, and proposed system impact. |
| [ADR-0001: Exclude duplicate detection](adr/0001-exclude-duplicate-detection-from-auto-post.md) | Ido | Explain the dataset limitations, rejected duplicate signals, duplicate-posting risk, and conditions for reconsideration. |
| [ADR-0002: Exclude merchant data](adr/0002-merchant-not-used.md) | Aviv | Explain masked merchant names and the effects on completeness, categorization, duplicate detection, and search. |
| [ADR-0003: Categorization with the Item Category Map and an LLM fallback](adr/0003-categorization-item-table-with-llm-fallback.md) | Gal | Explain the alternatives, spend weighting, human confirmations, category provenance, and unresolved fallback criteria. |
| [ADR-0004: Independent OCR second reader](adr/0004-second-reader-as-auto-post-signal.md) | Ido | Explain the three alternatives, disagreement and missing-value rules, independence, and accuracy versus auto-post tradeoffs. |
| [Glossary](glossary.md) | Aviv | Explain the key terms, domain relationships, and consistent use of terms across the specs. |
| [Verifiability](verifiability.md) | Gal | Explain requirement claims, validation methods, pass criteria, and evaluation of the arithmetic-retry hook. |

**Balance:** Aviv owns three parts, Gal owns three parts, and Ido owns three parts.
The single proposal has one owner. Each of the four ADRs has one owner.

## Basis in the journal

- The [December 3 session](journal.md#2026-12-03--openspec-requirements-proposal) records shared work by all three members on the proposal, five specs, and ADR-0001 through ADR-0003.
  Their individual assignments above distribute interview preparation, not historical credit.
- The [December 5 session](journal.md#2026-12-05--project-glossary-and-adr-0004) records shared glossary and ADR-0004 work by Aviv and Ido.
  This map separates those responsibilities: Aviv owns the glossary, and Ido owns ADR-0004.
- The December 5 session assigns verifiability to Gal.
  This map preserves that assignment.

The whole team prepares to discuss the process, collaboration, difficulties, and unresolved questions.
