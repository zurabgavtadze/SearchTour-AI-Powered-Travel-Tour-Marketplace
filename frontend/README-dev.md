# SearchTour frontend — dev reliability notes

## Why you sometimes see `Cannot find module './958.js'` (or similar)
This error means the server is trying to load a compiled chunk from `frontend/.next/server/chunks/###.js`, but that file isn’t there.

In practice, this happens when the `.next` folder gets **partially written** or **goes stale/corrupt** (often after a crash/forced stop while rebuilding).

## Fast fix (recommended)
Use the clean scripts so the server always starts from a fresh `.next` output:

- Dev: `npm run dev:clean`
- Prod-like: `npm run start:clean`

## Also important
Only one process can listen on port 3000. If you run `dev` and then run `start`, the second one will fail with `EADDRINUSE`.

If you ever suspect something is still running, kill the process that’s listening on 3000, then rerun the clean script.
