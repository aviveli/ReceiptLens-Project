"""DSPy signatures for extracting receipt details and suggesting categories."""

import dspy


class ReceiptExtractionSignature(dspy.Signature):
    """Read the receipt and capture the details that are actually visible.

    Keep the receipt's wording for item names. Don't guess when something is
    missing or hard to read. Use null for unknown values. Return only a JSON
    object with line_items (name, quantity, unit_price, line_total), date,
    currency, subtotal, tax, service_charge, discount, and total. Use YYYY-MM-DD
    for dates, three-letter uppercase currency codes, and decimal strings for
    amounts. Include every field, using null when an optional value is not
    shown, and use an empty array when no line items can be read.
    """

    receipt_image: dspy.Image = dspy.InputField(
        desc="An image of a receipt. Read the printed details without filling in anything that is not visible."
    )
    extraction: str = dspy.OutputField(
        desc="The receipt details as one JSON object, following the fields and rules in the instructions."
    )


class CategorySuggestionSignature(dspy.Signature):
    """Use the item names to choose one expense category for the whole receipt.

    Pick the category that you think best describes the purchase. If no specific category
    fits, choose "Other" if it's on the list. Return the category name exactly
    as it appears in the list, with no explanation of the choosing.
    """

    item_names: list[str] = dspy.InputField(
        desc="The names of the items to categorize."
    )
    allowed_categories: list[str] = dspy.InputField(
        desc="The complete list of category names you may choose from."
    )
    category_suggestion: str = dspy.OutputField(
        desc="Exactly one category name copied from the allowed categories."
    )
