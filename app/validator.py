"""Deterministic financial math audit and confidence-based routing."""

from decimal import Decimal

from app.schemas import InvoiceExtraction, ValidationResult

DEFAULT_CONFIDENCE_THRESHOLD = 0.85
DEFAULT_MATH_TOLERANCE = Decimal("0.01")


def validate_invoice(
    extraction: InvoiceExtraction,
    *,
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
    tolerance: Decimal = DEFAULT_MATH_TOLERANCE,
) -> ValidationResult:
    """Audit extracted invoice math and confidence score, returning routing status and errors."""
    errors: list[str] = []

    items_sum = Decimal("0.00")
    for idx, item in enumerate(extraction.items, start=1):
        expected_item_total = item.quantity * item.unit_price
        if abs(expected_item_total - item.total_price) > tolerance:
            errors.append(
                f"Item {idx} ('{item.description}') math mismatch: "
                f"{item.quantity} * {item.unit_price} = {expected_item_total:.2f}, "
                f"got {item.total_price:.2f}."
            )
        items_sum += item.total_price

    if not extraction.items and extraction.subtotal > tolerance:
        errors.append(
            f"No line items extracted: subtotal {extraction.subtotal:.2f} has no itemized breakdown."
        )
    elif extraction.items and abs(items_sum - extraction.subtotal) > tolerance:
        errors.append(
            f"Subtotal mismatch: sum(items) = {items_sum:.2f}, got {extraction.subtotal:.2f}."
        )

    expected_total = extraction.subtotal + extraction.tax
    if abs(expected_total - extraction.total_amount) > tolerance:
        errors.append(
            f"Total mismatch: subtotal ({extraction.subtotal:.2f}) + "
            f"tax ({extraction.tax:.2f}) = {expected_total:.2f}, "
            f"got {extraction.total_amount:.2f}."
        )

    if extraction.confidence_score < confidence_threshold:
        errors.append(
            f"Low confidence score: {extraction.confidence_score:.2f} < "
            f"{confidence_threshold:.2f}."
        )

    status = "approved" if not errors else "needs_review"
    return ValidationResult(status=status, validation_errors=errors)
