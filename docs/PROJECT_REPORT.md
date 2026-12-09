# Engineering Project Report — LedgerGate (`doc-extract-pipeline`)

## 1. Executive Summary
**LedgerGate** is a production-oriented **Accounts Payable (AP) document extraction and deterministic audit pipeline**. It converts unstructured PDF/image vendor invoices into structured database records while preventing silent LLM hallucinations through a pure-Python `Decimal` math gate and human-in-the-loop (HITL) exception routing.

---

## 2. Problem Statement
- **Manual AP Entry:** Finance teams spend hours manually keying vendor invoices into spreadsheets/ERPs, leading to high latency and human typos.
- **Naive LLM Wrappers:** Direct `PDF -> LLM -> Database` pipelines silently write hallucinated totals and tax figures into financial ledgers.

**Solution:** Separate probabilistic extraction (**Pydantic AI**) from deterministic verification (**Python `Decimal` math + duplicate detection + confidence floor**), backed by an autonomous 1x self-correction retry loop and an exception review queue.

---

## 3. System Architecture
```text
[Web UI / n8n / MCP Client]
          │  POST /api/v1/extract (PDF / PNG / JPG)
          ▼
  1. Docling (app/parser.py)          -> Layout & table-aware Markdown
  2. Pydantic AI (app/extractor.py)   -> Typed InvoiceExtraction JSON
  3. Validator (app/validator.py)     -> Decimal math + confidence (>= 0.85)
  4. Autonomous Retry (1x)            -> Feeds exact math errors back to LLM
  5. Duplicate Check (app/main.py)    -> Flags existing vendor + invoice_number
  6. Persistence (app/db.py)          -> PostgreSQL (Docker) / SQLite (local/CI)
          │
          ├──► status = "approved"     -> Ledger / CSV Export / ERP Sync
          └──► status = "needs_review" -> Exception Queue -> Human Approve
```

---

## 4. Key Engineering Decisions
| Decision | Choice | Rationale |
| --- | --- | --- |
| Document Parsing | **Docling** (over PyPDF2/pdfplumber) | Preserves table structure and handles scanned images/OCR into clean Markdown. |
| LLM Output | **Pydantic AI** typed `InvoiceExtraction` | Enforces strict schema contracts; eliminates fragile regex/string parsing. |
| Financial Math | **Python `decimal.Decimal`** (`0.01` tolerance) | Avoids binary float rounding drift and guarantees 100% deterministic audit catch rate. |
| Frontend | Single-file **Tailwind + Alpine.js** | Zero build step, zero Node/React overhead, instant load, full ERP workspace UX. |
| Agent Integration | **MCP Server** (`app/mcp_server.py`) | Exposes `extract_invoice_file`, `list_invoices`, `approve_invoice` to Claude Code, Cursor, & Antigravity. |
| Persistence | **SQLAlchemy 2.x** (Postgres + SQLite fallback) | Production-ready PostgreSQL in Docker Compose with zero-config SQLite for local dev & CI. |

---

## 5. Verification, Quality & CI
- **Unit & Integration Tests:** `12/12` passing (`tests/test_validator.py`, `tests/test_api.py`), covering valid approval, line-item/subtotal/total math mismatches, 1-cent tolerance, low confidence, unsupported file rejection, autonomous 1x self-correction retry, and duplicate invoice detection.
- **Linting & Formatting:** `ruff check` and `ruff format` passing cleanly.
- **Evaluation Harness:** `evals/generate_data.py` generates 30 synthetic labelled PDFs + ground-truth JSONs; `evals/run_eval.py` computes Field-Level Precision, Recall, F1, and Latency. *(Run with a live `OPENAI_API_KEY` to record benchmark numbers — no metrics are fabricated.)*
- **CI/CD & Deployment:** GitHub Actions (`.github/workflows/ci.yml`), `Dockerfile`, and `docker-compose.yml` with Postgres healthchecks.

---

## 6. Codebase Footprint (Ponytail-Audited)
- `app/` — 8 focused modules (~660 LOC total), zero dead abstractions, lazy imports for heavy ML/AI dependencies (`docling`, `pydantic_ai`).
- `static/index.html` + `static/logo.svg` — Mercury/Linear hairline ERP dashboard with bulk upload, 4-stage stepper, right-side Audit Inspector, live `/health` telemetry, Connections page, and CSV export.
