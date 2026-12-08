# TASKS.md — Agile Sprint Backlog (P3)

## Epic 1: Foundation & Spec Setup
- [x] **US-1.1:** Initialize repo structure, `AGENT.md`, `docs/`, and pinned `requirements.txt`.
- [x] **US-1.2:** Implement `app/schemas.py` and `app/validator.py` with unit tests (`tests/test_validator.py`).
  - *AC:* Valid invoices return `approved`; math errors and confidence < 0.85 return `needs_review`.

## Epic 2: Core Extraction Engine & Persistence
- [x] **US-2.1:** Implement `app/parser.py` using Docling to convert PDF to Markdown.
- [x] **US-2.2:** Implement `app/extractor.py` using Pydantic AI to return `InvoiceExtraction`.
- [x] **US-2.3:** Implement `app/db.py` (SQLAlchemy models for `invoices` table) and `app/main.py` REST endpoints.
  - *AC:* `POST /api/v1/extract` processes a real PDF end-to-end and persists to DB.

## Epic 3: Frontend Dashboard (Tailwind + Alpine.js)
- [ ] **US-3.1:** Build `static/index.html` with drag-and-drop PDF upload, live extraction result card, and KPI counters.
- [ ] **US-3.2:** Add "Needs Review" tab with error badges and one-click "Approve" button calling `PATCH /api/v1/invoices/{id}/approve`.

## Epic 4: Evaluation Harness, Docker & CI
- [ ] **US-4.1:** Create `evals/generate_data.py` to produce 30 labelled PDFs + ground truth JSONs.
- [ ] **US-4.2:** Create `evals/run_eval.py` to output Field-Level Precision, Recall, F1, and Latency table.
- [ ] **US-4.3:** Add `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, and complete `README.md`.

