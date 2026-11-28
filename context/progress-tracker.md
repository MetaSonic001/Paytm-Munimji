# Progress Tracker

Update this file after every meaningful implementation change.

## Current Phase

- Core demo complete and tested (backend, Expo app, web Soundbox/pay/console). Now: Jarvis-style wake word, deterministic voice router, streaming TTS, guards, evals.

## Current Goal

- Hackathon-ready end-to-end demo of Munimji for 29 Nov 2026 (Mumbai).

## Completed

- Context files filled (overview, architecture, UI, standards, workflow).
- Data: real Mumbai (Borivali) weather from Open-Meteo (560 days), festival calendar 2025–26, facts.csv with sources, calibration params, lender products (fictional lenders), RAG docs.
- Simulator: 1,206 merchants × 545 days (657k rows), 6 Mumbai demo shops incl. Rahul General Stores (Borivali West).
- Documents: 2 handwritten Devanagari khata pages (Kalam font, phone-photo effects) + 2 GST-style supplier bills, with ground-truth JSON.
- Backend (FastAPI): embedded Postgres 16 + pgvector via pgserver (Docker removed), Chronos-2 forecast + Monte Carlo, LightGBM+SHAP diagnosis, RAG (bge-small + pgvector), policy R1–R9, planner, LangGraph loop with approval interrupt, MCP server (15 tools, Streamable HTTP, bearer auth), voice (Groq Whisper → English pivot → Edge TTS), OCR, pay links, WebSocket events, console APIs.
- Smoke test `backend/tests/smoke_test.py`: all core steps pass without Groq.

## Measured results (simulation / synthetic data)

- Forecast backtest (9 windows): Chronos-2 with covariates MAPE 18.9% vs 28.0% without covariates vs 38.1% seasonal-naive; ~0.4 s/forecast on CPU.
- Diagnosis: LightGBM 91.7% accuracy (300 held-out merchants) vs 45.3% for a depth-4 decision tree → LightGBM + SHAP chosen.
- OCR bake-off (CPU): OCRia-nano-1 ~0.7–1.4 s/page, keeps row layout, reads handwritten Devanagari names well, occasional digit slips; PaddleOCR PP-OCRv5 (hi) reads all amounts but scrambles row order, ~5 s/page + 40 s load; OXR-1.0 needs ≥24 GB GPU (rejected).
- Impact simulation (labelled assumptions): missed repayments 51.9% → 9.7%.

## In Progress

- Nothing blocking. Remaining: test on a real phone (Expo Go) and real microphone for hands-free mode.

## Completed (voice v2)

- Deterministic voice brain (services/intent.py): guard → wake word → rules (hi/mr/Hinglish/en, spoken numbers) → templates from tool data; LLM only normalises unclear speech, agent only for open questions.
- Hands-free "Suno/Hey Munimji" on /soundbox (browser VAD → /api/voice/wake → 12 s awake window); streaming TTS (/api/tts/stream, ~0.9 s to first audio).
- Evals (tests/evals.py, data/evals/): 36/36 pass incl. CFO advice intent; app tap-to-talk with auto end-of-turn (expo-audio metering), 100% faithfulness, 6/6 attacks blocked, p50 11 ms deterministic; shown in console.

## Completed (later)

- Expo app (Home, Munimji, Udhaar, Bolo, onboard, scan) in Paytm style; verified in Expo web.
- Next.js web: /soundbox (device + QR standee + live captions), /pay/[id], /console (Overview, Merchants+SHAP, Lender cases, Impact & evidence, Live trace). Production build OK.
- Groq live: gpt-oss-120b agent (reasoning low), gpt-oss-20b translation, Whisper turbo, Qwen 3.8 vision second khata reader (₹14,200 exact).
- Fast paths for log_cash / ask_forecast / ask_udhaar: 2.3–3.7 s voice round trip; R8 enforcement on English replies.
- README, data/DATA_SPEC.md, start-all.ps1, requirements.txt.

## Completed (demo polish)

- What-if engine (forecast.what_if) → plan narrative + per-option before→after; voice what-if intent (names, all udhaar, supplier deferral to a named weekday).
- Payment chain visible: verify_payment → update_ledger → forecast_shortfall traces; Soundbox/app show gap before → after per payment; udhaar-only preselected so the gap shrinks live.
- Failure mode: stale AA bank data (console toggle) → Munimji warns + asks to refresh/confirm, loans paused (R7); refresh endpoint.
- Console "Live today" panel; multilingual: Whisper forced to merchant language (gu/ta tested), rules answer + R8-checked translation.
- DEMO_SCRIPT.md (stage script, judge-try list, fallbacks, tough questions). Tests: smoke ✓, demo_flow ✓, evals 39/39.

## Next Up

- Test on a real phone via Expo Go (LAN).

## Open Questions

- Groq models confirmed: gpt-oss-120b/20b, whisper-large-v3(-turbo), qwen/qwen3.8-27b.
- Exact 2026 festival dates marked "verify" in data/calendar/festivals.csv.

## Architecture Decisions

- pgserver instead of Docker Postgres: no Docker storage cost; pgvector 0.6.2 bundled.
- OCRia-nano-1 default OCR (fast, layout); PaddleOCR (Apache-2.0) switchable and the recommended production path for Paytm because OCRia's licence restricts large-company commercial use.
- Tools are plain functions (app/tools.py) exposed via MCP; the proactive LangGraph loop calls them in-process for latency, the conversational agent calls them over MCP.
- Demo "story": the distributor bill (scanned) creates the Thursday shortfall; the khata (scanned) provides the fix; no loan needed (R4).
- DEMO_TIME=10:30 in .env so quiet-hours rule doesn't block a late-night rehearsal.

## Session Notes

- Start backend: `cd backend; python app.py` (port 8000; re-launches with .venv). Web: `bun dev`. App: `npx expo start --lan`. LAN IP is auto-detected (no .env edits per network). Reset demo: POST /api/demo/reset. Full reseed: `python -m data_gen.seed`.
- Git: one repo at the project root (branch main, no commits yet). The template repo create-expo-app made inside mobile/ was removed.
- PaddleOCR lives in `backend/.venv-ocr` (OCR_ENGINE=paddle).
