"""MCP server exposing LedgerGate invoice extraction and audit tools."""

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from sqlalchemy import desc, select

from app.config import get_settings
from app.db import InvoiceModel, SessionLocal, init_db
from app.extractor import extract_invoice_from_markdown
from app.parser import parse_document_to_markdown
from app.validator import validate_invoice

mcp = MCPServer("ledgergate")


@mcp.tool()
async def extract_invoice_file(file_path: str) -> dict:
    """Parse a local PDF/image invoice, extract structured fields, audit math, and persist to DB."""
    init_db()
    path = Path(file_path)
    markdown = parse_document_to_markdown(path)
    extraction = await extract_invoice_from_markdown(markdown)
    settings = get_settings()
    audit = validate_invoice(
        extraction,
        confidence_threshold=settings.confidence_threshold,
        tolerance=settings.math_tolerance,
    )

    with SessionLocal() as db:
        record = InvoiceModel(
            filename=path.name,
            vendor_name=extraction.vendor_name,
            invoice_number=extraction.invoice_number,
            invoice_date=extraction.invoice_date,
            subtotal=extraction.subtotal,
            tax=extraction.tax,
            total_amount=extraction.total_amount,
            confidence_score=extraction.confidence_score,
            status=audit.status,
            validation_errors=audit.validation_errors,
            raw_extraction=extraction.model_dump(mode="json"),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return {
            "id": record.id,
            "vendor_name": record.vendor_name,
            "invoice_number": record.invoice_number,
            "total_amount": str(record.total_amount),
            "confidence_score": record.confidence_score,
            "status": record.status,
            "validation_errors": record.validation_errors,
        }


@mcp.tool()
def list_invoices(status: str | None = None) -> list[dict]:
    """List persisted invoices, optionally filtered by 'approved' or 'needs_review'."""
    init_db()
    with SessionLocal() as db:
        stmt = select(InvoiceModel).order_by(desc(InvoiceModel.created_at), desc(InvoiceModel.id))
        if status:
            stmt = stmt.where(InvoiceModel.status == status)
        rows = db.scalars(stmt).all()
        return [
            {
                "id": r.id,
                "filename": r.filename,
                "vendor_name": r.vendor_name,
                "invoice_number": r.invoice_number,
                "total_amount": str(r.total_amount),
                "status": r.status,
                "validation_errors": r.validation_errors,
            }
            for r in rows
        ]


@mcp.tool()
def approve_invoice(invoice_id: int) -> dict:
    """Approve a flagged invoice in the review queue and post it to the ledger."""
    init_db()
    with SessionLocal() as db:
        record = db.get(InvoiceModel, invoice_id)
        if record is None:
            return {"error": f"Invoice #{invoice_id} not found."}
        record.status = "approved"
        db.commit()
        return {"id": record.id, "status": record.status, "vendor_name": record.vendor_name}


if __name__ == "__main__":
    mcp.run()
