"""Unit tests for deterministic invoice validation and routing."""

from datetime import date
from decimal import Decimal

from app.schemas import InvoiceExtraction, LineItem
from app.validator import validate_invoice


def _valid_invoice(**overrides) -> InvoiceExtraction:
    payload = {
        "vendor_name": "Acme Corp",
        "invoice_number": "INV-1001",
        "invoice_date": date(2026, 1, 15),
        "items": [
            LineItem(
                description="Cloud Hosting",
                quantity=Decimal("2"),
                unit_price=Decimal("50.00"),
                total_price=Decimal("100.00"),
            ),
            LineItem(
                description="Support Plan",
                quantity=Decimal("1"),
                unit_price=Decimal("25.00"),
                total_price=Decimal("25.00"),
            ),
        ],
        "subtotal": Decimal("125.00"),
        "tax": Decimal("12.50"),
        "total_amount": Decimal("137.50"),
        "confidence_score": 0.96,
    }
    payload.update(overrides)
    return InvoiceExtraction(**payload)


def test_valid_invoice_is_approved() -> None:
    result = validate_invoice(_valid_invoice())
    assert result.status == "approved"
    assert result.validation_errors == []


def test_item_math_mismatch_routes_to_needs_review() -> None:
    invoice = _valid_invoice(
        items=[
            LineItem(
                description="Cloud Hosting",
                quantity=Decimal("2"),
                unit_price=Decimal("50.00"),
                total_price=Decimal("120.00"),
            )
        ],
        subtotal=Decimal("120.00"),
        tax=Decimal("12.00"),
        total_amount=Decimal("132.00"),
    )
    result = validate_invoice(invoice)
    assert result.status == "needs_review"
    assert any("Item 1" in err for err in result.validation_errors)


def test_subtotal_mismatch_routes_to_needs_review() -> None:
    invoice = _valid_invoice(
        subtotal=Decimal("130.00"),
        tax=Decimal("10.00"),
        total_amount=Decimal("140.00"),
    )
    result = validate_invoice(invoice)
    assert result.status == "needs_review"
    assert any("Subtotal mismatch" in err for err in result.validation_errors)


def test_missing_line_items_routes_to_needs_review() -> None:
    invoice = _valid_invoice(items=[])
    result = validate_invoice(invoice)
    assert result.status == "needs_review"
    assert any("No line items extracted" in err for err in result.validation_errors)


def test_total_mismatch_routes_to_needs_review() -> None:
    invoice = _valid_invoice(total_amount=Decimal("150.00"))
    result = validate_invoice(invoice)
    assert result.status == "needs_review"
    assert any("Total mismatch" in err for err in result.validation_errors)


def test_low_confidence_routes_to_needs_review() -> None:
    invoice = _valid_invoice(confidence_score=0.84)
    result = validate_invoice(invoice)
    assert result.status == "needs_review"
    assert any("Low confidence score" in err for err in result.validation_errors)


def test_within_one_cent_tolerance_is_approved() -> None:
    invoice = _valid_invoice(total_amount=Decimal("137.51"))
    result = validate_invoice(invoice)
    assert result.status == "approved"
    assert result.validation_errors == []
