# SearchTour Frontend

Next.js (App Router) frontend for a global travel marketplace for multi-day organized tours.
It consumes the backend **`POST /chat`** API and renders tour discovery results, policy explanations,
pricing/refund explanations, and AI-assisted answers grounded in backend truth.

The frontend is **not a source of truth**. It does **not** calculate prices, refunds, eligibility,
or policy decisions. It only renders what the backend returns.

## Tech stack

- **Next.js** (App Router)
- **TypeScript**
- **React**
- **Styling:** global CSS + CSS Modules (`app/globals.css`, `*.module.css`)
	- Tailwind CSS is **not** configured in this repo (no Tailwind dependency/config present).
- **Markdown rendering:** `react-markdown` + `remark-gfm`
- **Runtime validation (where used):** `zod`
- **HTTP client:** Fetch API (Next.js / Node runtime)

## Integration with the backend

### Backend endpoint

- **Endpoint:** `POST /chat`
- **Backend base URL:** configured via `FASTAPI_URL` (see Environment variables)

The frontend sends user questions to the backend and displays the backend-produced answer,
citations, and (in development) optional debug traces.

### Request shape (contract)

The request body includes:

- `question` — string
- `session_id` — string
- `history` — array of previous turns (messages)
- `context` — object (optional), typically:
	- `locale`
	- optional filters (when applicable)

The exact keys and optional filter structure must match the backend contract.

### Response shape (contract)

The backend returns:

- `answer` — plain text
- `citations` — array of grounding references
- optional debug trace — development only

The frontend renders the response and does not reinterpret or recompute business rules.

### Important boundaries

- The frontend **never calls LLMs directly**.
- The frontend **never performs business logic** (prices, refunds, eligibility, policy decisions).
- The frontend **never queries Chroma** or backend tools directly.

## Content sources (canonical inputs for backend RAG)

This repo contains content that is also ingested by the backend retrieval pipeline:

- `content/tours/*.json` — tour data (canonical tour documents)
- `content/docs/**` — guides and policies (Markdown)

These sources are treated as canonical inputs for the backend.

## Repo structure

Key folders under `frontend/`:

- `app/`
	- Next.js App Router routes, layouts, and pages.
	- Includes route handlers under `app/api/` (commonly used as a thin adaptor/proxy layer).

- `src/components/`
	- Reusable UI components used across pages.

- `src/lib/`
	- Shared utilities and integration helpers (API helpers, parsing/validation helpers, shared types).

- `content/`
	- Canonical content (Markdown + JSON) used for frontend pages and backend ingestion.

- `public/`
	- Static assets served by Next.js (images, icons, media).

- `styles/`
	- Shared CSS primitives (base/core/tokens).

- `scripts/`
	- Local scripts for validating/working with content (for example, tour JSON validation).

## Installation & running

### 1) Node.js version requirement

This frontend uses **Next.js 15.x** and **React 19.x**.
Use a modern Node.js version compatible with Next.js 15 (recommended **Node.js 20+**).

### 2) Install dependencies

This project is set up to use **npm** (see `package.json` scripts).

```bash
npm install
```

### 3) Environment variables (`.env.local`)

Create `frontend/.env.local` (or copy from `.env.example`).

Required:

- `FASTAPI_URL` — base URL where the backend is reachable

Example:

```bash
FASTAPI_URL=http://127.0.0.1:8000
```

Do not commit `.env.local`. Do not put secrets in frontend env files.

### 4) Run the dev server

```bash
npm run dev
```

Dev server typically runs at `http://localhost:3000`.

#### Dev reliability note

If you ever see errors like `Cannot find module './958.js'` (or similar), the `.next` directory may be stale/corrupt.
Use the clean dev script:

```bash
npm run dev:clean
```

### 5) Build for production

```bash
npm run build
```

### 6) Run production server (local)

```bash
npm run start
```

For a clean prod-like run (clears `.next` first):

```bash
npm run start:clean
```

### 7) Lint

```bash
npm run lint
```

## Notes

- Only one process can bind to port 3000. If `dev` is running, `start` will fail with `EADDRINUSE`.
- If you hit odd behavior after crashes/restarts, prefer the clean scripts (`dev:clean` / `start:clean`).
