# SearchTour (monorepo)

A production-minded, dev-friendly monorepo for **SearchTour**:

- **Frontend**: Next.js App Router (TypeScript + CSS Modules)
- **Backend**: FastAPI (Python 3.11+) — **scaffolding only for now**

No AI assistant endpoints, LangChain chains, embeddings, or Chroma usage are implemented yet. This repo only sets up the structure and environment strategy so those can be added safely later.

## Architecture

- Browser talks to **Next.js** (`http://localhost:3000`)
- Next.js will call the backend over HTTP using:
  - `NEXT_PUBLIC_API_BASE_URL` (e.g. `http://localhost:8000`)
- Backend exposes a small, CORS-enabled API boundary:
  - `GET /health`
  - `GET /version`

## Environment / secrets strategy

### Frontend
- Public env vars must start with `NEXT_PUBLIC_`.
- Copy `frontend/.env.example` to `frontend/.env.local`.
- **Never** put secrets in frontend env vars (they’re shipped to the browser).

### Backend
- Copy `backend/.env.example` to `backend/.env`.
- `backend/.env` is gitignored.
- Backend env file contains placeholders for future LLM provider keys and Chroma persistence settings. **No code uses those yet**.

## Local dev

## Tours: data model + folder organization

If you're trying to understand how tours are stored, validated, listed, published, deleted, and how `/trips` + the dashboard connect to the filesystem, see:

- `TOURS_ARCHITECTURE.md`

## Local-only Admin Dashboard (tour CMS)

This repo includes a **local-only** admin dashboard at:

- `http://localhost:3000/dashboard`

It’s a WordPress + ACF–style editor used to create and update tour JSON files.

### How publishing works

- The dashboard validates your input with the canonical Zod `TourSchema`.
- Clicking **Publish** sends a request to an internal API route: `POST /api/tours/write`.
- That route writes (or overwrites) a file at `content/tours/{id}.json`.
- The public pages (`/trips` and `/trips/[slug]/[id]`) read directly from `content/tours/*.json`, so published tours show up immediately.

### Important notes

- **No authentication** (intended for local demos only).
- **No database** (filesystem is the source of truth).
- **Overwrites are allowed**: publishing again with the same `id` updates the same JSON file.

### Option A: run both services together

From repo root:

```zsh
npm install
npm run dev
```

This starts:
- Frontend on `http://localhost:3000`
- Backend on `http://localhost:8000`

### Option B: run in two terminals

Frontend:

```zsh
cd frontend
npm install
npm run dev
```

Backend:

```zsh
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Backend notes

- CORS is enabled using `CORS_ORIGINS` from `backend/.env`.
- A request-id middleware generates a UUID (or respects incoming `x-request-id`) and returns `x-request-id` on responses.
- Logging is a minimal JSON formatter placeholder.
- Rate limiting settings exist as env placeholders **but are not enforced yet**.

## Planned (later)

- LangChain orchestration
- Chroma persistence at `backend/data/chroma`
- Provider selection via `LLM_PROVIDER` and related keys
- Real rate-limiting and observability

