# SearchTour tours: where things live + how data flows

This doc is a practical map of **how tours are organized** in the `SearchTour/` monorepo.

If you remember only one rule:

> **`content/tours/*.json` is the single source of truth for published tours.**

---

## Quick folder map

### Monorepo root

- `content/`
  - `tours/` ✅ **published tour JSON files** (source of truth)
  - `drafts/` ✅ **draft tour JSON files** saved from the dashboard (not published)

### Frontend (Next.js)

- `frontend/`
  - `app/` → Next.js App Router routes
  - `src/lib/tours/` → Tour Zod schema + filesystem loaders
  - `public/` → Static files served by Next (images, SVGs, etc)
    - `public/media/...` is where tour images must live

### Backend (FastAPI)

- `backend/` → currently scaffolding only; tours are not stored/served from backend.

---

## Published tours (single source of truth)

### Where published tours live

**Location:** `SearchTour/content/tours/*.json`

Each file is named by the tour id:

- `content/tours/5DCAT.json`
- `content/tours/FM01.json`
- etc.

### JSON schema (Zod)

**Canonical schema:** `frontend/src/lib/tours/schema.ts`

Important exports:

- `TourSchema` – Zod schema used for validation
- `Tour` – TypeScript type inferred from schema
- `parseTour(data)` – validates and throws a human-friendly error message

**Validation behavior:**

- If a JSON file is invalid, it must not silently “half render”.
- `parseTour()` throws an error with a readable list of field problems.

---

## How the app reads tours (filesystem loaders)

### Loader file

**Location:** `frontend/src/lib/tours/loaders.ts`

Key functions:

- `getAllTours()` – reads **every** `content/tours/*.json` file
- `getTourById(id)` – reads `content/tours/{id}.json`
- `getTourBySlugAndId(slug, id)` – loads by id and checks `tour.slug === slug`

### Why the loader uses `process.cwd()`

Inside the Next.js app, `process.cwd()` is the `frontend/` folder.

So these functions compute the published tour folder like:

- `frontend/..` → monorepo root
- then `content/tours`

Result:

- `path.join(process.cwd(), "..", "content", "tours")`

### Cache behavior (important)

Tours are stored on disk and can change while the server is running.

To prevent stale lists/pages:

- the loader calls `noStore()` (Next cache opt-out for dynamic content)
- routes that use filesystem reads are configured as dynamic:
  - `export const dynamic = "force-dynamic"`
  - `export const revalidate = 0`

---

## Trips pages (/trips)

### Trips index

**Route:** `frontend/app/trips/page.tsx`

Behavior:

- calls `getAllTours()`
- renders a card for each tour

Contract:

- If a file exists in `content/tours/*.json` → it must appear on `/trips`.
- If it’s deleted → it must disappear from `/trips` immediately.

### Trips detail

**Route:** `frontend/app/trips/[slug]/[id]/page.tsx`

Behavior:

- loads via `getTourBySlugAndId(slug, id)`
- if no tour (missing file) → calls `notFound()` → Next returns 404

URL rule:

- **`id`** must match the filename and JSON `id`
- **`slug`** must match JSON `slug`

Examples:

- ✅ `/trips/5-day-caucasus-adventure/5DCAT`
- ❌ `/trips/wrong-slug/5DCAT` → 404
- ❌ `/trips/anything/DELETEDID` → 404

---

## Dashboard (local-only CMS)

### What it is

The dashboard is a local admin UI for creating, publishing, and deleting tour JSON.

It is intentionally:

- **no auth**
- **no database**
- **writes directly to disk**

### Dashboard routes

The dashboard uses real routes (not a single “tab state” page):

- `/dashboard/create` – Create Product editor
- `/dashboard/listed` – Listed Tours table

These are wrapped by:

- `frontend/app/dashboard/layout.tsx` (sidebar layout)

The old `/dashboard` route redirects to `/dashboard/create`.

### Create Product (publish)

**UI:** `frontend/app/dashboard/CreateProductEditor.tsx`

When you click Publish:

- the UI sends `POST /api/tours/write`
- body is validated by Zod `TourSchema`
- the API writes (or overwrites) `content/tours/{id}.json`

**API route:** `frontend/app/api/tours/write/route.ts`

After writing the tour JSON, it triggers Next route revalidation:

- `/trips`
- `/dashboard`
- `/trips/{slug}/{id}`

### Listed Tours (published list)

**Server component:** `frontend/app/dashboard/ToursList.tsx`

- calls `getAllTours()`
- passes tours to the client table

**Client component:** `frontend/app/dashboard/ToursTableClient.tsx`

- renders a table
- calls DELETE API when you click “Delete”

### Delete tour

**API route:** `frontend/app/api/tours/[id]/route.ts` (DELETE)

Behavior:

- deletes exactly one file: `content/tours/{id}.json`
- does **not** delete images
- revalidates `/dashboard` and `/trips`

If the file doesn’t exist:

- returns HTTP 404 JSON

---

## Drafts

Draft tours (work-in-progress) are intentionally stored separately.

- `content/drafts/*.json`

These do not appear on `/trips` until published.

API routes:

- `frontend/app/api/drafts/route.ts`
- `frontend/app/api/drafts/[id]/route.ts`

---

## Images (why they might not load)

### The rule

Next.js serves static assets from:

- `frontend/public/...`

So any tour image path in JSON must be a URL that starts with `/` and points into `public/`.

Example:

- JSON: `"/media/tours/5DCAT/Caucasus-Adventure-Tour-Cover.jpeg"`
- File must exist at: `frontend/public/media/tours/5DCAT/Caucasus-Adventure-Tour-Cover.jpeg`

### Where tour images live

Recommended layout:

- `frontend/public/media/tours/{ID}/...`

The JSON should reference them with:

- `/media/tours/{ID}/...`

### Next/Image notes

- Local images must start with `/`.
- Remote images require `next.config.ts images.domains` config (not needed for local `/public`).

---

## “Where do I change X?” cheat sheet

- Tour JSON structure / validation rules:
  - `frontend/src/lib/tours/schema.ts`

- File reading logic (single source of truth):
  - `frontend/src/lib/tours/loaders.ts`

- Trips list page:
  - `frontend/app/trips/page.tsx`

- Trip detail page:
  - `frontend/app/trips/[slug]/[id]/page.tsx`

- Dashboard Create Product UI:
  - `frontend/app/dashboard/CreateProductEditor.tsx`

- Dashboard Listed Tours UI:
  - `frontend/app/dashboard/ToursList.tsx`
  - `frontend/app/dashboard/ToursTableClient.tsx`

- Publish endpoint:
  - `frontend/app/api/tours/write/route.ts`

- Delete endpoint:
  - `frontend/app/api/tours/[id]/route.ts`

---

## Common gotchas

1) **Stale Next server running**

If you keep seeing deleted tours in `/trips` even after deleting JSON files, it’s often because an old Next process is still running and serving stale output.

2) **Port 3000 already in use**

Only one dev/prod server can listen on :3000 at a time.

3) **Invalid JSON**

A broken tour JSON file will throw via `parseTour()`. Fix the file to restore the tour.

4) **Images not found**

If JSON points to `/media/...` but the file isn’t in `frontend/public/media/...`, Next will 404 those assets.
