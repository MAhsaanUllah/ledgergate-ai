# ARCHITECTURE.md — System Design

## 1. Data Flow
1. **Ingestion:** Client (Web UI or n8n HTTP node) sends file to FastAPI `/api/v1/extract`.
2. **Document Conversion (`parser.py`):** Docling `DocumentConverter` runs layout analysis + table structure recognition, outputting structured Markdown.
3. **LLM Structuring (`extractor.py`):** Pydantic AI agent takes the Markdown and returns a validated `InvoiceExtraction` model.
4. **Deterministic Gate (`validator.py`):** Pure Python math checks and confidence threshold (`0.85`) assign `approved` or `needs_review` + human-readable `validation_errors`.
5. **Persistence (`db.py`):** Record saved to PostgreSQL (or SQLite locally) with raw extracted JSON and audit trail.
6. **Presentation (`static/index.html`):** Alpine.js fetches `/api/v1/invoices` and renders KPIs, Approved table, and Review Queue actions.

## 2. Failure Modes & Mitigations
- **LLM Hallucinates Totals:** Caught by `validator.py` math check -> routed to `needs_review`.
- **Blurry Scan:** Low `confidence_score` (< 0.85) -> routed to `needs_review`.
- **API / LLM Timeout:** FastAPI returns clean `502` error without corrupting DB state.

