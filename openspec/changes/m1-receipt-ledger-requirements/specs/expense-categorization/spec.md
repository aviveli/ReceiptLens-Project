# Spec Delta

## Purpose

Assigns each receipt one expense category from a fixed list. A deterministic item-name table comes first, and the LLM is used only when the table cannot decide, so LLM use stays small and every category can be traced to its source.

## ADDED Requirements

### Requirement: Fixed category list
The system SHALL assign each receipt exactly one category from a fixed, versioned list, or `UNCATEGORIZED`. No component, including the LLM, SHALL create a category outside the list.

#### Scenario: Category outside the list
- **WHEN** any categorization step produces a value that is not on the list
- **THEN** that value is discarded and is not stored as the receipt's category

### Requirement: Item table first
The system SHALL normalize each line-item name and look it up in the item table. If at least one item matches, the receipt's category SHALL be the matched category with the largest total spend among matched items; ties SHALL use the earlier category in the fixed category-list order. Its source SHALL be `item_table`. The LLM SHALL NOT be called.

#### Scenario: Spend decides
- **WHEN** a receipt has "latte" (Food & Dining, 30000) and "phone charger" (Shopping, 90000), both in the table
- **THEN** the receipt is categorized as Shopping with source `item_table`
- **AND** no LLM call is made

#### Scenario: Name variants normalize
- **WHEN** the table contains "latte" and a receipt line reads "LATTE  (L)"
- **THEN** the line matches "latte"

### Requirement: LLM fallback when no item matches
When no line item matches the table, the system SHALL ask the LLM to choose a category, giving it only the line-item names and the category list, never the image. A valid answer SHALL be stored with source `llm`. An invalid answer or a failed call SHALL result in `UNCATEGORIZED` with source `none`.

#### Scenario: Valid fallback
- **WHEN** no item matches and the LLM returns "Groceries"
- **THEN** the receipt is categorized as Groceries with source `llm`

#### Scenario: Invalid fallback
- **WHEN** no item matches and the LLM returns a value not on the list
- **THEN** the receipt is categorized as `UNCATEGORIZED` with source `none`

### Requirement: Categorization does not block posting
The category SHALL NOT be one of the auto-post gates. A receipt whose category came from the LLM, or is `UNCATEGORIZED`, SHALL be flagged for category confirmation without blocking the posting of its amounts.

#### Scenario: LLM-categorized receipt passes all gates
- **WHEN** a receipt passes every auto-post gate and its category came from the LLM
- **THEN** it is auto-posted and flagged for category confirmation

### Requirement: Learn from human confirmation
When a human confirms or corrects a receipt's category, the system SHALL add its normalized line-item names that have no match in the item table under the confirmed category. Names already in the table SHALL NOT be changed; a name mapped to a different category SHALL be reported as a conflict. For a posted receipt, the confirmation SHALL also be recorded in the ledger (see expense-ledger, "Category confirmation event").

#### Scenario: Table grows
- **WHEN** a human confirms "Groceries" for a receipt with the unmatched item "beras 5kg"
- **THEN** "beras 5kg" maps to Groceries in the table
- **AND** the next receipt containing it is categorized without an LLM call

#### Scenario: Mixed receipt
- **WHEN** a receipt has "latte" (already mapped to Food & Dining) and the unmatched item "usb cable", and a human confirms Shopping
- **THEN** "usb cable" maps to Shopping
- **AND** "latte" still maps to Food & Dining

#### Scenario: Existing mapping kept
- **WHEN** "water" already maps to Groceries and a human confirms Food & Dining for a receipt containing "water"
- **THEN** the mapping for "water" is not changed and the conflict is reported

### Requirement: Measure LLM usage
The system SHALL report the share of receipts categorized by each source (`item_table`, `llm`, `none`) over a chosen period.

#### Scenario: Usage report
- **WHEN** 100 receipts were categorized in the period: 70 by the table, 25 by the LLM and 5 left uncategorized
- **THEN** the report shows 70% item_table, 25% llm and 5% none
