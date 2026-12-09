---
title: LedgerGate
emoji: 🛡️
colorFrom: gray
colorTo: indigo
sdk: gradio
app_file: app.py
---

# doc-extract-pipeline (LedgerGate)

Invoice extraction & deterministic audit pipeline built with **FastAPI**, **Docling**, **Pydantic AI**, **SQLAlchemy 2.x**, and a single-file **Tailwind + Alpine.js** review dashboard.

## Quick Start (Local)
```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` for the dashboard, or `http://127.0.0.1:8000/docs` for Swagger UI.

## Docker Compose (FastAPI + PostgreSQL)
```bash
docker compose up --build
```

## Tests & Evals
```bash
python -m pytest -v
python evals/generate_data.py
python evals/run_eval.py
```

## MCP Server (Claude Code / Cursor / Agents)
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
