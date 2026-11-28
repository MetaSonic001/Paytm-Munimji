# Code Standards

## General

- Keep it simple: demo-grade but clean. No speculative abstractions.
- One source of truth per concept (tools live in the MCP server; services are plain functions).
- Fail soft for the demo: every external dependency (Groq, Edge TTS, OCR model) has a fallback path.

## Python (backend)

- Python 3.12, type hints, Pydantic models for request/response bodies.
- Plain SQL via psycopg 3 (`app/db.py` helpers). No ORM.
- Services are pure-ish functions taking a connection; routes stay thin.
- Config only from `.env` via `app/config.py`.

## TypeScript (mobile, web)

- Strict TypeScript. API base URL is auto-derived (mobile: Expo's host; web: the page's own host, port 8000; backend pay links: detected LAN IP). `EXPO_PUBLIC_API_URL` / `NEXT_PUBLIC_API_URL` / `WEB_BASE_URL` only override it.
- Shared API types duplicated minimally in `mobile/src/api.ts` and `web/lib/api.ts`.

- Mobile user-facing text goes through `mobile/src/lib/i18n.ts` (`tr` / `useT`), with Hindi, Marathi and English for every key. Hindi/Marathi headings show the English underneath in small type. Prefer plain words ("लगभग पक्का") over finance terms ("85% chance").

## Styling

- Use the tokens in `ui-context.md` only (`mobile/src/theme.ts`, `web/app/globals.css`).

## API Routes

- Prefix `/api`. Validate input with Pydantic. Return JSON objects (never bare lists at top level for new routes).
- Realtime events over `/ws` as `{type, payload, ts}`.

## Data and Storage

- Generated data is reproducible (`--seed 42`). `python -m data_gen.seed` rebuilds the DB.
- Large files (images, audio) on disk under `data/` or `backend/static/`, paths in DB.

## File Organization

- `backend/app/routes/` — HTTP routes by area (merchant, actions, voice, docs, console, pay)
- `backend/app/services/` — business logic
- `mobile/app/` — expo-router screens; `mobile/src/` — api, theme, components
- `web/app/` — Next.js routes; `web/lib/` — api client
