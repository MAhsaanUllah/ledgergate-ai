"""Strict Pydantic v2 schemas for invoice extraction, validation, and API responses."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

InvoiceStatus = Literal["approved", "needs_review"]


class LineItem(BaseModel):
    """Single invoice line item."""

    description: str = Field(..., min_length=1)
    quantity: Decimal = Field(..., gt=Decimal("0"))
    unit_price: Decimal = Field(..., ge=Decimal("0"))
    total_price: Decimal = Field(..., ge=Decimal("0"))


class InvoiceExtraction(BaseModel):
    """Typed invoice structure returned by Pydantic AI."""

    vendor_name: str = Field(..., min_length=1)
    invoice_number: str = Field(..., min_length=1)
    invoice_date: date
    items: list[LineItem] = Field(default_factory=list)
    subtotal: Decimal = Field(..., ge=Decimal("0"))
    tax: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"))
    total_amount: Decimal = Field(..., ge=Decimal("0"))
    confidence_score: float = Field(..., ge=0.0, le=1.0)


class ValidationResult(BaseModel):
    """Deterministic audit and routing outcome."""

    status: InvoiceStatus
    validation_errors: list[str] = Field(default_factory=list)


class ApproveRequest(BaseModel):
    """Optional human reviewer audit note on approval."""

    reviewer_note: str | None = Field(default=None, max_length=500)


class DbInvoiceRecord(BaseModel):
    """API response schema for a persisted invoice record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    file_hash: str | None = None
    filename: str
    vendor_name: str
    invoice_number: str
    invoice_date: date
    subtotal: Decimal
    tax: Decimal
    total_amount: Decimal
    confidence_score: float
    status: InvoiceStatus
    validation_errors: list[str] = Field(default_factory=list)
    raw_extraction: dict
    approved_at: datetime | None = None
    reviewer_note: str | None = None
    created_at: datetime
