"""Integration tests for FastAPI endpoints against an isolated SQLite DB."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.main import approve_invoice, extract_invoice, health_check, list_invoices
from app.schemas import InvoiceExtraction, LineItem


def _run(coro):
    # Drive coroutine directly without OS socketpair/threadpool (sandbox-safe).
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    raise RuntimeError("Coroutine yielded unexpectedly")


@pytest.fixture()
def db(tmp_path: Path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", future=True)
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _sample(*, total_amount: Decimal = Decimal("110.00"), confidence: float = 0.95):
    return InvoiceExtraction(
        vendor_name="Globex LLC",
        invoice_number="INV-2026-01",
        invoice_date=date(2026, 2, 10),
        items=[
            LineItem(
                description="API Subscription",
                quantity=Decimal("1"),
                unit_price=Decimal("100.00"),
                total_price=Decimal("100.00"),
            )
        ],
        subtotal=Decimal("100.00"),
        tax=Decimal("10.00"),
        total_amount=total_amount,
        confidence_score=confidence,
    )


class _FakeUpload:
    def __init__(self, filename: str, data: bytes = b"%PDF-1.4 fake"):
        self.filename = filename
        self._data = data

    async def read(self) -> bytes:
        return self._data


def _upload(name: str, data: bytes = b"%PDF-1.4 fake") -> _FakeUpload:
    return _FakeUpload(filename=name, data=data)


def test_health_endpoint() -> None:
    assert health_check() == {"status": "ok"}


def test_extract_valid_invoice_approved(db, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.parse_document_to_markdown", lambda _: "# Invoice")

    async def fake_extract(_: str, **__) -> InvoiceExtraction:
        return _sample()

    monkeypatch.setattr("app.main.extract_invoice_from_markdown", fake_extract)

    rec = _run(extract_invoice(file=_upload("invoice.pdf"), db=db))
    assert rec.status == "approved"
    assert rec.validation_errors == []


def test_extract_flagged_then_approve(db, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.parse_document_to_markdown", lambda _: "# Invoice")

    async def fake_extract(_: str, **__) -> InvoiceExtraction:
        return _sample(total_amount=Decimal("999.00"), confidence=0.92)

    monkeypatch.setattr("app.main.extract_invoice_from_markdown", fake_extract)

    rec = _run(extract_invoice(file=_upload("bad.pdf"), db=db))
    assert rec.status == "needs_review"
    assert len(list_invoices(status_filter="needs_review", db=db)) == 1

    approved = approve_invoice(invoice_id=rec.id, db=db)
    assert approved.status == "approved"


def test_extract_rejects_unsupported_extension(db) -> None:
    with pytest.raises(HTTPException) as exc:
        _run(extract_invoice(file=_upload("notes.txt", b"hello"), db=db))
    assert exc.value.status_code == 400


def test_self_correction_retry_recovers_bad_math(
    db, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.main.parse_document_to_markdown", lambda _: "# Invoice")
    calls = {"n": 0}

    async def fake_extract(
        _: str, feedback: str | None = None, **__
    ) -> InvoiceExtraction:
        calls["n"] += 1
        if calls["n"] == 1:
            return _sample(total_amount=Decimal("999.00"))
        assert feedback is not None
        return _sample(total_amount=Decimal("110.00"))

    monkeypatch.setattr("app.main.extract_invoice_from_markdown", fake_extract)
    rec = _run(extract_invoice(file=_upload("retry.pdf"), db=db))
    assert calls["n"] == 2
    assert rec.status == "approved"


def test_duplicate_invoice_flagged_needs_review(
    db, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.main.parse_document_to_markdown", lambda _: "# Invoice")

    async def fake_extract(_: str, **__) -> InvoiceExtraction:
        return _sample()

    monkeypatch.setattr("app.main.extract_invoice_from_markdown", fake_extract)
    first = _run(extract_invoice(file=_upload("inv1.pdf"), db=db))
    second = _run(extract_invoice(file=_upload("inv1_dup.pdf"), db=db))
    assert first.status == "approved"
    assert second.status == "needs_review"
    assert any("Duplicate invoice" in e for e in second.validation_errors)
