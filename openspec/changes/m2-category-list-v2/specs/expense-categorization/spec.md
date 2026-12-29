# Spec Delta

## MODIFIED Requirements

### Requirement: Fixed category list
The system SHALL assign each receipt exactly one category from a fixed, versioned list, or `UNCATEGORIZED`. Version 2 of the list, in tie-break order, is: Food & Dining, Groceries, Transport, Shopping, Health, Entertainment, Bills & Utilities, Other, Bags, Fees. Bags and Fees are secondary categories. No component, including the LLM, SHALL create a category outside the list.

#### Scenario: Category outside the list
- **WHEN** any categorization step produces a value that is not on the list
- **THEN** that value is discarded and is not stored as the receipt's category

### Requirement: Item Category Map first
The system SHALL normalize each line-item name and look it up in the Item Category Map. If at least one item matches a category that is not secondary, the system SHALL choose, among those categories, the one with the largest total spend of matched items. If categories tie, the system SHALL choose the earlier category in the fixed category-list order. If every named item matches a secondary category, the system SHALL choose among the secondary categories by the same rule. In both cases the system SHALL record `item_table` as the source and SHALL NOT call the LLM.

#### Scenario: Spend decides
- **WHEN** a receipt has "latte" (Food & Dining, 30000) and "phone charger" (Shopping, 90000), both in the Item Category Map
- **THEN** the receipt is categorized as Shopping with source `item_table`
- **AND** no LLM call is made

#### Scenario: Name variants normalize
- **WHEN** the Item Category Map contains "latte" and a receipt line reads "LATTE  (L)"
- **THEN** the line matches "latte"

#### Scenario: A bag never outweighs other items
- **WHEN** a receipt has "latte" (Food & Dining, 20000) and "plastic bag" (Bags, 90000), both in the Item Category Map
- **THEN** the receipt is categorized as Food & Dining with source `item_table`
- **AND** no LLM call is made

#### Scenario: Only bags and fees
- **WHEN** every item on a receipt maps to Bags or Fees
- **THEN** the receipt is categorized as the secondary category with the larger matched spend, with source `item_table`

### Requirement: LLM fallback when no item matches
When no line item matches a category that is not secondary, and at least one named item does not match the Item Category Map, the system SHALL ask the LLM to choose a category. The system SHALL send only the names of the unmatched line items and the category list, not the image. The system SHALL store a valid answer with source `llm`. An invalid answer or a failed call SHALL result in `UNCATEGORIZED` with source `none`.

#### Scenario: Valid fallback
- **WHEN** no item matches and the LLM returns "Groceries"
- **THEN** the receipt is categorized as Groceries with source `llm`

#### Scenario: Unmatched items beside a bag
- **WHEN** a receipt has "vandoolen" (not in the map) and "plastik 25" (Bags)
- **THEN** the LLM receives only "vandoolen"
- **AND** the stored category has source `llm` and is flagged for confirmation

#### Scenario: Invalid fallback
- **WHEN** no item matches and the LLM returns a value not on the list
- **THEN** the receipt is categorized as `UNCATEGORIZED` with source `none`
