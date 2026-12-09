# LedgerGate (`ledgergate-ai`)

Zero-blind-trust **Accounts Payable (AP) Invoice Extraction & Deterministic Financial Audit Pipeline** built with **FastAPI**, **Docling**, **Pydantic AI**, **SQLAlchemy 2.x**, **MCP**, and a single-file **Tailwind + Alpine.js** ERP dashboard.

---

## Architecture

```text
[Web UI / Bulk Upload / n8n / MCP Client]
                 │  POST /api/v1/extract (PDF / PNG / JPG)
                 ▼
  1. SHA-256 Idempotency (app/main.py) -> Returns cached record on exact duplicate file
  2. Docling (app/parser.py)           -> Layout & table-aware Markdown
  3. Pydantic AI (app/extractor.py)    -> Typed InvoiceExtraction (Gemini / OpenAI / DeepSeek BYOK)
  4. Audit Gate (app/validator.py)     -> Deterministic Decimal math (0.01) + confidence (>= 0.85)
  5. Autonomous 1x Retry               -> Feeds exact math errors back to LLM before HITL
  6. Duplicate Check + Persistence     -> PostgreSQL (Docker) / SQLite (local & CI)
                 │
                 ├──► status = "approved"     -> Ledger / CSV Export
                 └──► status = "needs_review" -> Exception Queue -> Human Approve + Audit Trail
```

## Key Features
- **Zero Blind Trust:** Pure Python `Decimal` math verifies every line item, subtotal, and grand total.
- **Autonomous Self-Correction:** 1x feedback-driven LLM retry on math mismatch before routing to humans.
- **SHA-256 Idempotency & Duplicate Detection:** Zero wasted LLM calls on re-uploaded files; flags duplicate `vendor + invoice_number`.
- **Multi-Provider BYOK:** Supports `google-gla:gemini-2.5-flash`, `openai:gpt-4o-mini`, and `deepseek:deepseek-chat` via `.env` or browser-memory Settings modal.
- **Reviewer Audit Trail & CSV Export:** Captures `approved_at` UTC timestamp + `reviewer_note`, with 1-click CSV export.
- **MCP Server:** Exposes `extract_invoice_file`, `list_invoices`, and `approve_invoice` to Claude Code, Cursor, and Antigravity.

---

## Quick Start (Local)
```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` (ERP Dashboard) or `http://127.0.0.1:8000/docs` (Swagger API).

## Docker Compose (FastAPI + PostgreSQL)
```bash
docker compose up --build
```

## Tests & Evaluation Harness
```bash
python -m pytest -v
python evals/generate_data.py
python evals/run_eval.py
```

## MCP Server (Claude Code / Cursor / Antigravity)
```json
{
  "mcpServers": {
    "ledgergate": {
      "command": "python",
      "args": ["-m", "app.mcp_server"]
    }
  }
}
```
