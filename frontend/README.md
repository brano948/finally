# FinAlly frontend

Next.js (TypeScript, Tailwind) trading terminal UI, built as a static export.

- `npm install` is the only setup step.
- `npm run dev` serves on http://localhost:3000 and rewrites `/api` requests to the
  backend at `BACKEND_URL` (default `http://localhost:8000`).
- `npm run build` produces the static export in `out/`, which the backend serves.
- `npm test` runs Vitest.
