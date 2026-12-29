"""Deterministic receipt equations. Missing values are never written back."""

from dataclasses import dataclass
from decimal import Context, Decimal, localcontext

from services.ai.contracts import GateStatus, ReceiptExtraction

ZERO = Decimal(0)


@dataclass(frozen=True)
class ArithmeticMismatch:
    calculation: str
    field: str
    expected: Decimal
    printed: Decimal


@dataclass(frozen=True)
class ArithmeticResult:
    tolerance: Decimal
    mismatches: tuple[ArithmeticMismatch, ...]
    missing_fields: tuple[str, ...]

    @property
    def status(self) -> GateStatus:
        if self.mismatches:
            return GateStatus.FAIL
        return GateStatus.NOT_APPLICABLE if self.missing_fields else GateStatus.PASS

    def retry_hint(self) -> str:
        return "\n".join(
            f"{m.calculation} = {m.expected}; {m.field} reads {m.printed}; tolerance = {self.tolerance}."
            for m in self.mismatches
        )


def check_arithmetic(receipt: ReceiptExtraction, tolerance: Decimal = ZERO) -> ArithmeticResult:
    if not tolerance.is_finite() or tolerance < ZERO:
        raise ValueError("Arithmetic tolerance must be finite and non-negative")

    amounts = (tolerance, receipt.subtotal, receipt.tax, receipt.service_charge, receipt.discount, receipt.total)
    operands = [amount for amount in amounts if amount is not None]
    operands.extend(
        amount for item in receipt.line_items
        for amount in (item.quantity, item.unit_price, item.line_total) if amount is not None
    )
    # Fit the product of two operands and a sum of all operands without ambient rounding.
    integer_places = max(1, max(amount.adjusted() + 1 for amount in operands))
    fraction_places = max(0, max(-int(amount.as_tuple().exponent) for amount in operands))
    precision = 2 * (integer_places + fraction_places) + len(str(len(operands))) + 1
    mismatches: list[ArithmeticMismatch] = []
    missing: list[str] = []

    def compare(calculation: str, field: str, expected: Decimal, printed: Decimal) -> None:
        if abs(expected - printed) > tolerance:
            mismatches.append(ArithmeticMismatch(calculation, field, expected, printed))

    with localcontext(Context(prec=precision)):
        line_sum = ZERO
        if not receipt.line_items:
            missing.append("line_items")
        for index, item in enumerate(receipt.line_items):
            field = f"line_items[{index}]"
            if item.line_total is None:
                missing.append(f"{field}.line_total")
                continue
            line_sum += item.line_total
            if item.quantity is not None and item.unit_price is not None:
                compare(
                    f"{field}.quantity * {field}.unit_price", f"{field}.line_total",
                    item.quantity * item.unit_price, item.line_total,
                )
        all_lines_present = not missing
        if all_lines_present and receipt.subtotal is not None:
            compare("sum of line totals", "subtotal", line_sum, receipt.subtotal)
        if receipt.total is None:
            missing.append("total")
        elif receipt.subtotal is not None or all_lines_present:
            base = receipt.subtotal if receipt.subtotal is not None else line_sum
            base_name = "subtotal" if receipt.subtotal is not None else "sum of line totals"
            compare(
                f"{base_name} + tax + service_charge - discount", "total",
                base + (receipt.tax or ZERO) + (receipt.service_charge or ZERO) - (receipt.discount or ZERO),
                receipt.total,
            )

    return ArithmeticResult(tolerance, tuple(mismatches), tuple(missing))
