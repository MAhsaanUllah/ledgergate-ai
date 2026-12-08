# SPEC.md — Document AI Pipeline (P3)

## 1. Problem & Goal
Manual invoice data entry is slow and error-prone, while naive LLM extraction silently inserts hallucinated numbers into databases. This system automates invoice extraction while guaranteeing data integrity via deterministic validation and human-in-the-loop review routing.

## 2. Functional Requirements
- **FR-1 (Upload & Parse):** Accept PDF or PNG/JPG invoices via `POST /api/v1/extract` and convert layout/tables into clean Markdown via Docling.
- **FR-2 (Typed Extraction):** Extract `vendor_name`, `invoice_number`, `invoice_date`, `items[]`, `subtotal`, `tax`, `total_amount`, and `confidence_score` (0.0–1.0).
- **FR-3 (Deterministic Audit):** Verify `sum(item.total_price) == subtotal`, `subtotal + tax == total_amount`, and `confidence_score >= 0.85`.
- **FR-4 (Queue Routing):** Route passing invoices to `status = "approved"` and failing/low-confidence invoices to `status = "needs_review"`.
- **FR-5 (Human Review UI):** Provide a clean web dashboard (`GET /`) to upload invoices, view approved records, inspect flagged errors, and approve/correct items in the review queue (`PATCH /api/v1/invoices/{id}/approve`).
- **FR-6 (Webhook Security for P5/n8n):** Support optional `X-API-Key` header verification so external workflows (n8n) can trigger extractions securely.

## 3. API Contract
- `GET /health` -> `{"status": "ok"}`
- `POST /api/v1/extract` (multipart/form-data `file`) -> Returns `DbInvoiceRecord` JSON (`201 Created`).
- `GET /api/v1/invoices?status=approved|needs_review` -> Returns list of invoice records.
- `PATCH /api/v1/invoices/{id}/approve` -> Updates status from `needs_review` to `approved` after human verification.

## 4. Non-Functional & Evaluation Targets
- **Extraction Accuracy:** Field-level F1 >= 0.90 across 30 labelled test documents.
- **Audit Accuracy:** 100% catch rate on deterministic math mismatches.
- **CI/CD:** GitHub Actions runs `pytest` on every push.

