"""Hugging Face Spaces entrypoint launching the FastAPI LedgerGate app on port 7860."""

import os
import uvicorn

os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/ledgergate.db")

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.environ.get("PORT", "7860")))
