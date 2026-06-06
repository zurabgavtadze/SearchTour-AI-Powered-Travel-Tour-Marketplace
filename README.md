# SearchTour: AI-Powered Multi-Day Tour Marketplace

SearchTour is a full-stack travel product for discovering, explaining, and managing multi-day organized tours. It combines a Next.js storefront, a FastAPI backend, and a local content workflow so tour data, policies, and AI-assisted answers stay grounded in structured source data rather than free-form generation.

## What It Does

- Presents a travel marketplace for multi-day tours
- Lets visitors browse tour listings and detailed trip pages
- Provides AI-assisted travel answers grounded in backend truth
- Includes a local admin dashboard for creating and publishing tour JSON files
- Uses policies and guided content to explain pricing, eligibility, refunds, and trip details clearly

## Features

- Next.js App Router frontend with reusable components and CSS Modules
- FastAPI backend with deterministic business logic and RAG-ready architecture
- Structured tour content stored as JSON files
- Markdown-based policy and guide content for retrieval and explanation
- Local-only dashboard for publishing and updating tours
- Safety-focused design that keeps calculations and factual decisions out of the LLM layer

## Tech Stack

- Frontend: Next.js, React, TypeScript, CSS Modules
- Backend: FastAPI, Python 3.11+, Pydantic
- AI / RAG: LangChain-compatible architecture, ChromaDB, OpenAI-compatible provider flow
- Tooling: npm, pytest, mypy, ESLint

## Setup and Run

### Prerequisites

- Node.js 20+
- Python 3.11+

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Full local run

Run the frontend and backend in separate terminals using the commands above. The app is built to work locally without any extra deployment step.

## What I Learned / Skills Demonstrated

- Building a full-stack product with a clean frontend-backend contract
- Designing deterministic systems where AI explains decisions instead of inventing them
- Structuring content-driven applications with JSON and Markdown as source-of-truth inputs
- Working with FastAPI, Next.js, TypeScript, Python, and CSS Modules in one repository
- Organizing a public-ready codebase with local-only tooling, environment separation, and repo hygiene

## Project Notes

- The backend is designed to keep business rules deterministic and auditable.
- The admin dashboard is intended for local/demo use rather than production authentication flows.
- Tour content and policy documents are stored in the repository so the app can run without a database.
