<div align="center">
  <img src="static/logo.svg" alt="LedgerGate Logo" width="68" height="68" />
  <h1>LedgerGate (<code>ledgergate-ai</code>)</h1>
  <p><strong>Zero-Blind-Trust Accounts Payable Extraction &amp; Deterministic Financial Audit Engine</strong></p>
  <p>
    <a href="https://github.com/MAhsaanUllah/ledgergate-ai/actions/workflows/ci.yml"><img src="https://github.com/MAhsaanUllah/ledgergate-ai/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+" /></a>
    <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.130%2B-009688?logo=fastapi&logoColor=white" alt="FastAPI" /></a>
    <a href="https://github.com/DS4SD/docling"><img src="https://img.shields.io/badge/Parser-IBM%20Docling-0F62FE" alt="Docling" /></a>
    <a href="https://ai.pydantic.dev/"><img src="https://img.shields.io/badge/Extraction-Pydantic%20AI-E92063?logo=pydantic&logoColor=white" alt="Pydantic AI" /></a>
    <a href="app/mcp_server.py"><img src="https://img.shields.io/badge/MCP-Server%20Ready-18181B" alt="MCP Ready" /></a>
    <a href="tests/"><img src="https://img.shields.io/badge/Pytest-15%20passed-10B981?logo=pytest&logoColor=white" alt="Pytest 15 passed" /></a>
    <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-71717a.svg" alt="License: MIT" /></a>
  </p>
  <br />
  <img src="docs/dashboard_preview.png" alt="LedgerGate ERP Dashboard Preview" width="100%" />
</div>

---

## Demo

<div align="center">
  <a href="docs/demo.mp4"><img src="docs/demo_preview.gif" alt="LedgerGate demo: upload, deterministic audit, human approval, CSV export" width="100%" /></a>
</div>

Upload → Docling parse → typed Pydantic AI extraction → deterministic `Decimal` audit → human approval in the exception queue → CSV export. Recorded locally with `gemma2:2b` via Ollama; the full 78-second video is in [`docs/demo.mp4`](docs/demo.mp4).

---

## Why LedgerGate Exists

Most "AI invoice extractors" are thin `PyPDF2 -> LLM -> Database` wrappers. In real accounting workflows, **LLMs are probabilistic** — a single hallucinated digit silently corrupts financial ledgers.

**LedgerGate separates probabilistic extraction from deterministic financial verification:**

| Failure Mode in Naive LLM Pipelines | How LedgerGate Solves It |
| --- | --- |
| Multi-column PDF tables & scans break `PyPDF2` | **IBM Docling** layout + table structure recognition -> clean Markdown |
| Raw `json.loads()` breaks on malformed LLM responses | **Pydantic AI** enforces strict typed `InvoiceExtraction` v2 contracts |
| LLM hallucinates `100.00 + 12.50 = 115.00` | **Deterministic `Decimal` Audit Gate** checks every line item, subtotal, and total (`±0.01`) |
| Minor extraction slip immediately bothers a human | **Autonomous 1x Self-Correction Retry** feeds exact math errors back to the LLM |
| Re-uploading the same PDF burns LLM tokens twice | **SHA-256 File Idempotency** returns the cached DB record immediately (`0` LLM cost) |
| Same invoice submitted under a different filename | **Duplicate Invoice Detection** flags matching `vendor_name + invoice_number` |
| Unverified overrides destroy audit compliance | **Human-in-the-Loop (HITL) Exception Queue** records UTC `approved_at` + `reviewer_note` |

---

## System Architecture

```mermaid
flowchart LR
    A["Invoice Upload (PDF / PNG / JPG)"] --> B["SHA-256 Idempotency Cache"]
    B -->|Cache Hit| G[("PostgreSQL / SQLite")]
    B -->|New File| C["Docling Layout Parser (Markdown)"]
    C --> D["Pydantic AI Agent (Gemini / OpenAI / DeepSeek)"]
    D --> E{"Deterministic Decimal Audit Gate"}
    E -->|Math Error - 1x Retry| D
    E -->|Pass and Unique| F["Approved"]
    E -->|Mismatch or Low Confidence| H["Needs Review (HITL Queue)"]
    F --> G
    H --> G
    H -->|Human Approve + Note| F
```

---

## Core Capabilities

- **ERP-Grade Zero-Build Dashboard (`static/index.html`):** Mercury/Linear hairline light-mode UI built with Tailwind CSS + Alpine.js (no Node/React build bloat). Includes bulk drag-and-drop upload, live 4-stage pipeline stepper, right-side Audit Inspector & `/health` telemetry logs, Connections setup view, and one-click CSV export.
- **Multi-Provider BYOK (Bring Your Own Key):** Run via `.env` or browser-memory session headers (`X-LLM-Model`, `X-LLM-API-Key`) across **Google Gemini (`gemini-2.5-flash`)**, **OpenAI (`gpt-4o-mini`)**, and **DeepSeek (`deepseek-chat`)**.
- **Native MCP Server (`app/mcp_server.py`):** Exposes `extract_invoice_file`, `list_invoices`, and `approve_invoice` directly to **Claude Code**, **Cursor**, and **Antigravity**.
- **Webhook & Automation Security:** Optional `X-API-Key` header guard for headless **n8n / Gmail / Google Sheets / Slack** workflows.

---

## Repository Structure

```text
ledgergate-ai/
├── app/
│   ├── main.py          # FastAPI REST endpoints, SHA-256 idempotency, 1x retry, CSV export
│   ├── config.py        # Pydantic BaseSettings (.env configuration)
│   ├── db.py            # SQLAlchemy 2.x engine & InvoiceModel (PostgreSQL / SQLite)
│   ├── schemas.py       # Strict Pydantic v2 input/output contracts
│   ├── parser.py        # Docling PDF/Image -> Markdown wrapper
│   ├── extractor.py     # Pydantic AI typed extractor + multi-provider BYOK routing
│   ├── validator.py     # Pure-Python Decimal math & confidence router
│   └── mcp_server.py    # MCPServer tools for Claude Code / Cursor / Antigravity
├── static/
│   ├── index.html       # Single-file ERP SaaS workspace (Tailwind + Alpine.js)
│   └── logo.svg         # Vector brand mark & favicon
├── evals/
│   ├── generate_data.py # Generates 30 synthetic labelled invoice PDFs + ground-truth JSONs
│   └── run_eval.py      # Computes Field-Level Precision, Recall, F1, and Latency
├── tests/
│   ├── test_validator.py # Unit tests for deterministic math & tolerance routing
│   └── test_api.py       # Integration tests (idempotency, 1x retry, duplicates, audit trail)
├── docs/
│   ├── SPEC.md          # Functional requirements & API contracts
│   ├── ARCHITECTURE.md  # System data flow & failure modes
│   ├── TASKS.md         # Agile sprint backlog (Epics -> User Stories)
│   ├── PROJECT_REPORT.md # Executive engineering summary
│   ├── demo.mp4         # 78 s end-to-end demo (1080p)
│   └── demo_preview.gif # README preview of the demo
├── demo/
│   ├── record_demo.py   # Playwright screencast with in-page captions
│   ├── make_cards.py    # Renders the intro/outro title cards
│   └── build_video.py   # ffmpeg speed-up, crossfades, and GIF export
├── docker-compose.yml   # Production stack: FastAPI + PostgreSQL 16 (with healthchecks)
├── Dockerfile           # Python 3.11-slim container image
└── .github/workflows/ci.yml # Automated Ruff lint + Pytest suite on every push
```

---

## Quick Start

### Option 1: One-Command Open-Source Launch (Docker + PostgreSQL 16)
No manual `.env` setup required — clone, run one command, and paste your free Gemini / OpenAI / DeepSeek key directly in the UI **Settings (BYOK)** modal:
```bash
git clone https://github.com/MAhsaanUllah/ledgergate-ai.git && cd ledgergate-ai && docker compose up --build
```

### Option 2: Local Python (Zero-Config SQLite Fallback)
```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload
```
- **ERP Dashboard:** `http://127.0.0.1:8000`
- **Interactive OpenAPI Docs:** `http://127.0.0.1:8000/docs`

---

## REST API Contract

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Liveness check (`{"status": "ok"}`) |
| `POST` | `/api/v1/extract` | Upload PDF/PNG/JPG (`multipart/form-data`), parse, audit, and persist (`201 Created`) |
| `GET` | `/api/v1/invoices` | List invoices (optional `?status=approved` or `?status=needs_review`) |
| `GET` | `/api/v1/invoices/export.csv` | Stream ledger records as CSV for Excel / Google Sheets / ERP import |
| `PATCH` | `/api/v1/invoices/{id}/approve` | Approve an exception record with UTC `approved_at` and optional `reviewer_note` |

---

## MCP Server (Claude Code / Cursor / Antigravity)

**Option A — Local Python (`local.db`):**
```json
{
  "mcpServers": {
    "ledgergate": {
      "command": "python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "/path/to/ledgergate-ai"
    }
  }
}
```

**Option B — Docker Compose (`PostgreSQL`):**
```json
{
  "mcpServers": {
    "ledgergate": {
      "command": "docker",
      "args": ["compose", "exec", "-i", "api", "python", "-m", "app.mcp_server"],
      "cwd": "/path/to/ledgergate-ai"
    }
  }
}
```

Exposed MCP tools:
- `extract_invoice_file(file_path)` — Parse, extract, audit, and persist a local invoice file.
- `list_invoices(status)` — Query `approved` or `needs_review` records.
- `approve_invoice(invoice_id)` — Approve a flagged invoice into the ledger.

---

## Testing & Evaluation Harness

Run the unit and integration test suite (`15` tests, zero live LLM keys required):
```bash
ruff check --select E,F,I --ignore E501 app tests evals
python -m pytest -v
```

Generate the 30-invoice synthetic golden dataset and benchmark Field-Level Precision, Recall, F1, and Latency with your configured `MODEL_NAME`:
```bash
python evals/generate_data.py
python -m evals.run_eval
```

### Verified Local Benchmark (`ollama:gemma2:2b` · 1.6 GB · \$0 Cloud Cost)
Measured on `30` synthetic PDFs (`evals/dataset/`):

| Field | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| `vendor_name` | 1.000 | 1.000 | 1.000 |
| `invoice_number` | 1.000 | 1.000 | 1.000 |
| `invoice_date` | 1.000 | 1.000 | 1.000 |
| `subtotal` | 1.000 | 1.000 | 1.000 |
| `tax` | 1.000 | 1.000 | 1.000 |
| `total_amount` | 1.000 | 1.000 | 1.000 |

**Documents:** `30` · **Avg Latency:** `4.08s / doc` · **Cloud API Cost:** `$0.00`

---

## License
MIT
