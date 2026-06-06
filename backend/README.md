# SearchTour Backend (FastAPI + LangChain RAG)

SearchTour is a **FastAPI backend** for a global travel marketplace focused on **multi-day organized tours** (not a tour operator).

The system is **RAG-first** and **deterministic-first**:
- Deterministic tools and structured data are the source of truth
- RAG provides narrative evidence (policies, guides)
- LLMs are used **only for language** (summarization, explanation, translation)
- Hallucinations are explicitly guarded against

The backend can run in multiple modes:
- **Tools / rules-only mode** (no LLM, no RAG)
- **LLM mode** (language generation from deterministic truth)
- **LLM + RAG mode** (answers grounded in local content via Chroma)

Configuration is loaded from `backend/.env` via **Pydantic Settings** (`app/settings.py`).

---

## Key principles

- **Truth is deterministic**  
  Pricing, refunds, eligibility, and tour data come from deterministic logic.

- **RAG provides narrative truth**  
  Policies and guides are retrieved as evidence, not inferred.

- **LLMs are language-only**  
  LLMs never decide facts, eligibility, routing, or calculations.

- **No hallucinations**  
  All answers must be grounded in tool output and/or retrieved documents.

- **Explicit guards and fallbacks**  
  Citation markers and safety gates are enforced before returning responses.

---

## What this backend does NOT do

This backend intentionally does **not**:
- Execute bookings or payments
- Act as a tour operator
- Guarantee real-time availability
- Invent prices, policies, or eligibility rules
- Make business decisions using LLMs

All factual outputs must come from **deterministic tools** or **retrieved documents**.

---

## Tech stack

### Backend
- Python 3.11+
- FastAPI
- Pydantic (schemas + settings)

### AI / RAG
- LangChain (orchestration only; not authoritative)
- ChromaDB (vector store persisted under `data/chroma/`)
- OpenAI (primary provider for summarization / reasoning)
- Google Gemini (secondary provider; translation planned)

### Tooling
- pytest
- mypy
- setuptools (`pyproject.toml`)

### Frontend (context only)
- Next.js consumes `/chat`
- Canonical content lives in the frontend repo under `content/`
  - Markdown (policies, guides)
  - JSON (tours)

---

## Repository structure

```text
backend/
  app/                      # FastAPI application package
    api/                    # HTTP routes (e.g. /chat)
    services/               # Core orchestration + business logic
    schemas/                # Pydantic request/response + plan schemas
    store/                  # Storage gateways (e.g. Chroma init)
    observability/          # Debug trace / logging hooks
    main.py                 # FastAPI app wiring
    settings.py             # Pydantic Settings (loads from .env)
  scripts/
    ingest.py               # RAG ingestion entrypoint
    smoke.sh                # Smoke test script
  data/
    chroma/                 # Chroma persistence directory
  tests/                    # Pytest suite (acts as system spec)
  _legacy/                  # Deprecated experiments (not active)
  build/                    # Generated build artifacts (not source)
  .env                      # Local runtime config (do not commit)
  .env.example              # Safe example configuration
  pyproject.toml            # Dependencies + build config
  mypy.ini                  # mypy configuration
  pytest.ini                # pytest configuration



Router → Planner → Executor → (Tools + RAG) → Truth Packet
      → (LLM language) → Citations → Response
