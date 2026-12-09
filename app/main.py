"""FastAPI entry point, REST endpoints, and static UI mount."""

import csv
import hashlib
import io
import tempfile
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import InvoiceModel, get_db, init_db
from app.extractor import extract_invoice_from_markdown
from app.parser import SUPPORTED_EXTENSIONS, parse_document_to_markdown
from app.schemas import ApproveRequest, DbInvoiceRecord, InvoiceStatus
from app.validator import validate_invoice

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Ensure database tables exist on startup."""
    init_db()
    yield


app = FastAPI(title="doc-extract-pipeline", version="0.1.0", lifespan=lifespan)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Enforce optional X-API-Key header when API_KEY is configured."""
    settings = get_settings()
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header.",
        )


@app.get("/", include_in_schema=False)
def serve_dashboard() -> FileResponse:
    """Serve the single-page Tailwind + Alpine.js dashboard."""
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Dashboard UI not found.")
    return FileResponse(index_file)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Liveness health check."""
    return {"status": "ok"}


@app.post(
    "/api/v1/extract",
    response_model=DbInvoiceRecord,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
)
async def extract_invoice(
    file: UploadFile = File(...),
    x_llm_api_key: str | None = Header(default=None),
    x_llm_model: str | None = Header(default=None),
    x_openai_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> InvoiceModel:
    """Upload PDF/image, parse via Docling, extract via Pydantic AI, audit, and persist."""
    filename = file.filename or ""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. Allowed: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty."
        )

    # SHA-256 file idempotency: return existing record without re-running Docling/LLM
    file_hash = hashlib.sha256(contents).hexdigest()
    cached = db.scalars(
        select(InvoiceModel).where(InvoiceModel.file_hash == file_hash)
    ).first()
    if cached is not None:
        return cached

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(contents)
        tmp_path = Path(tmp.name)

    try:
        markdown = parse_document_to_markdown(tmp_path)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Document parsing failed: {exc}",
        ) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    effective_key = x_llm_api_key or x_openai_api_key
    try:
        extraction = await extract_invoice_from_markdown(
            markdown, model_name=x_llm_model, api_key=effective_key
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI extraction failed: {exc}",
        ) from exc

    settings = get_settings()
    audit = validate_invoice(
        extraction,
        confidence_threshold=settings.confidence_threshold,
        tolerance=settings.math_tolerance,
    )

    # Autonomous 1x self-correction retry when deterministic math fails
    if audit.validation_errors:
        try:
            retry_extraction = await extract_invoice_from_markdown(
                markdown,
                model_name=x_llm_model,
                api_key=effective_key,
                feedback="\n".join(audit.validation_errors),
            )
            retry_audit = validate_invoice(
                retry_extraction,
                confidence_threshold=settings.confidence_threshold,
                tolerance=settings.math_tolerance,
            )
            if len(retry_audit.validation_errors) < len(audit.validation_errors):
                extraction, audit = retry_extraction, retry_audit
        except Exception:
            pass

    # Deterministic duplicate invoice detection
    existing = db.scalars(
        select(InvoiceModel).where(
            InvoiceModel.vendor_name == extraction.vendor_name,
            InvoiceModel.invoice_number == extraction.invoice_number,
        )
    ).first()
    if existing is not None:
        audit.validation_errors.append(
            f"Duplicate invoice detected: {extraction.vendor_name} / {extraction.invoice_number} "
            f"(matches record #{existing.id})."
        )
        audit.status = "needs_review"

    record = InvoiceModel(
        file_hash=file_hash,
        filename=filename,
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
    return record


@app.get(
    "/api/v1/invoices",
    response_model=list[DbInvoiceRecord],
    dependencies=[Depends(verify_api_key)],
)
def list_invoices(
    status_filter: InvoiceStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[InvoiceModel]:
    """List persisted invoices, optionally filtered by status."""
    stmt = select(InvoiceModel).order_by(
        desc(InvoiceModel.created_at), desc(InvoiceModel.id)
    )
    if status_filter is not None:
        stmt = stmt.where(InvoiceModel.status == status_filter)
    return list(db.scalars(stmt).all())


@app.get(
    "/api/v1/invoices/export.csv",
    dependencies=[Depends(verify_api_key)],
)
def export_invoices_csv(
    status_filter: InvoiceStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Export invoices as CSV for Excel / Google Sheets / ERP import."""
    stmt = select(InvoiceModel).order_by(
        desc(InvoiceModel.created_at), desc(InvoiceModel.id)
    )
    if status_filter is not None:
        stmt = stmt.where(InvoiceModel.status == status_filter)
    rows = db.scalars(stmt).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "filename",
            "vendor_name",
            "invoice_number",
            "invoice_date",
            "subtotal",
            "tax",
            "total_amount",
            "confidence_score",
            "status",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.id,
                r.filename,
                r.vendor_name,
                r.invoice_number,
                r.invoice_date,
                r.subtotal,
                r.tax,
                r.total_amount,
                r.confidence_score,
                r.status,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=invoices_export.csv"},
    )


@app.patch(
    "/api/v1/invoices/{invoice_id}/approve",
    response_model=DbInvoiceRecord,
    dependencies=[Depends(verify_api_key)],
)
def approve_invoice(
    invoice_id: int,
    payload: ApproveRequest | None = None,
    db: Session = Depends(get_db),
) -> InvoiceModel:
    """Approve an invoice in the review queue with reviewer timestamp and optional note."""
    record = db.get(InvoiceModel, invoice_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found."
        )

    record.status = "approved"
    record.approved_at = datetime.now(timezone.utc)
    if payload and payload.reviewer_note:
        record.reviewer_note = payload.reviewer_note.strip()
    db.commit()
    db.refresh(record)
    return record
