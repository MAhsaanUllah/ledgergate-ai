# AGENT.md — Engineering Rules & Guardrails

## 1. Workflow Mandate (Spec-Driven)
- NEVER write implementation code without checking `docs/SPEC.md` and `docs/TASKS.md` first.
- Every task must satisfy its Acceptance Criteria and pass `pytest` before marking `[x]` in `docs/TASKS.md`.

## 2. Architecture & Stack Boundaries
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.x, Pydantic v2.
- **Parsing:** Docling ONLY for PDF/image layout and table extraction. Do not use PyPDF2 or pdfplumber.
- **AI Extraction:** Pydantic AI with typed `InvoiceExtraction` output. Never parse raw unstructured LLM strings.
- **Frontend:** Single-file `static/index.html` using Tailwind CSS (CDN) and Alpine.js (CDN). Do NOT introduce Node, React, Vite, or Streamlit.
- **Database:** PostgreSQL in production (`docker-compose`), SQLite fallback (`sqlite:///./local.db`) for zero-config local runs and CI tests.

## 3. Non-Negotiable Safety & Validation Rules
- **Zero Blind Trust:** AI output MUST pass through `app/validator.py` before DB persistence.
- **Deterministic Routing:** If `subtotal + tax != total_amount` (tolerance `0.01`), item math fails, OR `confidence_score < 0.85`, status MUST be set to `"needs_review"`.
- **No Fake Claims:** Never fabricate metrics or test counts in `README.md`. All numbers must come from `evals/run_eval.py`.

## 4. Code Quality
- Keep functions small, typed, and single-responsibility.
- Never hardcode API keys; load via `app/config.py` from `.env`.
# AGENT.md — Engineering Rules & Guardrails

## 1. Workflow Mandate (Spec-Driven)
- NEVER write implementation code without checking `docs/SPEC.md` and `docs/TASKS.md` first.
- Every task must satisfy its Acceptance Criteria and pass `pytest` before marking `[x]` in `docs/TASKS.md`.

## 2. Architecture & Stack Boundaries
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2.x, Pydantic v2.
- **Parsing:** Docling ONLY for PDF/image layout and table extraction. Do not use PyPDF2 or pdfplumber.
- **AI Extraction:** Pydantic AI with typed `InvoiceExtraction` output. Never parse raw unstructured LLM strings.
- **Frontend:** Single-file `static/index.html` using Tailwind CSS (CDN) and Alpine.js (CDN). Do NOT introduce Node, React, Vite, or Streamlit.
- **Database:** PostgreSQL in production (`docker-compose`), SQLite fallback (`sqlite:///./local.db`) for zero-config local runs and CI tests.

## 3. Non-Negotiable Safety & Validation Rules
- **Zero Blind Trust:** AI output MUST pass through `app/validator.py` before DB persistence.
- **Deterministic Routing:** If `subtotal + tax != total_amount` (tolerance `0.01`), item math fails, OR `confidence_score < 0.85`, status MUST be set to `"needs_review"`.
- **No Fake Claims:** Never fabricate metrics or test counts in `README.md`. All numbers must come from `evals/run_eval.py`.

## 4. Code Quality
- Keep functions small, typed, and single-responsibility.
- Never hardcode API keys; load via `app/config.py` from `.env`.

