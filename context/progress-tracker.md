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
- Documents: real handwritten khata page + handwritten supplier bill (photos) with ground-truth JSON; no generated pages remain.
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
- Next.js web: /soundbox (device + QR standee + live captions), /pay/[id], /console redesigned as "Merchant Health" (Overview, Worklist, Merchant 360, Lender reviews, Model quality, Audit log). Production build OK.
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
- Startup: backend prints only "starting...", then a checklist, "READY: safe to demo" and the URLs to open (uvicorn log_level=warning hides its 0.0.0.0 line and per-request logs) (Groq key, DB+forecast, RAG, OCR, voice). Noisy pgserver/httpx/HF logs silenced; HF_HUB_OFFLINE auto-set when Chronos-2 is cached. web/next.config.ts pins turbopack.root (a stray package-lock.json in C:/Users/shaun/projects made Next watch .pgdata and reload /console in a loop).
- Web: useEvents emits local "connected"/"disconnected" events; console shows a "Backend not reachable" banner and reloads all data on reconnect (no unhandled fetch errors); Soundbox reloads its QR on reconnect.
- PaddleOCR lives in `backend/.venv-ocr` (OCR_ENGINE=paddle).
- UI realism pass (28 Nov): data_gen/enrich.py gives the 1,200 background merchants realistic community-consistent shop/owner names and creates the 402 missing loans (sized to sales, DPD from missed EDIs); reset keeps them. New backend/app/console.py (overview, worklist, merchant 360). Console rebuilt (sidebar, worklist queues/priorities, SVG chart kit with tooltips, Sandbox badge, presenter tools). "(demo)" tags removed from lender names/RAG. Mobile forecast chart rebuilt; merchant-facing model jargon removed. Soundbox copy (payment request, announcements), test button moved under device. Tests accept MUNIMJI_URL; agent MCP port follows PORT. Verified: demo_flow + smoke ALL PASS, evals 39/39, screenshots of every console view.
- Real documents (28 Nov): the demo now uses the user's handwritten photos as the only samples (data/docs/khata/khata_rahul_nov2026.jpg, data/docs/bills/bill_shree_ganesh_handwritten.jpg, with ground truth). Generated pages archived in data/docs/_generated/. OCR: bill vision reader with qty×rate / total / GST checks; assumed 5-day due date when none written; khata names matched to a verified customer directory (data/customers/M_RAHUL.json, decoys included; never the current udhaar list); compact JSON + image-hash cache + one retry on Groq vision rate limit (~1,000 output tokens/min ≈ 2 scans/min). Results on the real photos: bill exact; khata amounts + ₹8,500 exact, names 3–4/5 after matching. New demo numbers: gap ₹11,493 (85%), udhaar what-if ₹5,100 → ₹6,393, first payment ₹11,493 → ₹9,093. demo_flow + smoke ALL PASS, evals 39/39.
- No AI-generated documents remain (28 Nov): data_gen/documents.py, its fonts and the generated pages were deleted. data/docs holds only the user's 5 photos + ground truth: khata_rahul_nov2026 (+_page2, Marathi, Devanagari digits), bill_shree_ganesh_handwritten, bill_om_sai_dairy (printed GST), bill_jai_bhavani_traders (planted qty×rate error). New: written-balance checksum with single-digit look-alike fix (१↔9 etc.), unique-first-name match, case-insensitive bill de-dup, scan screen shows exact overcharge. tests/ocr_eval.py: bills 3/3 exact incl. error caught; khata amounts 13/13, balances exact; names page2 5/6, page1 2–3/7 (all wrong ones flagged).
- Local OCR test (28 Nov): PaddleOCR-VL-1.6 via transformers 5 + CUDA torch on the RTX 3050: 1.9 GB VRAM, but 25–174 s/page, khata page 1 0/7 (repetition loop), page 2 amounts ok but names worse, no paid-row detection, handwritten bill total missed; printed GST bill exact. Rejected; venv and weights deleted, script kept (tests/paddle_vl_eval.py).
- Soundbox privacy + merchant onboarding (28 Nov): onboarding step "Munimji kahaan bole?" (app only / app + Soundbox; Munimji time preset: before opening & after closing (default) / anytime / never aloud; wake-word answers to phone or aloud; udhaar payment updates amount-only or detail). services/privacy.py decides every Soundbox utterance: speak / discreet ("message on your phone", no ₹ or names) / off; full text goes to the phone as munimji_note. Applied to payment announcements (Paytm "₹X received" unchanged; names + gap only in Munimji time), Soundbox briefing, wake-word answers and the soundbox_announce MCP tool. /api/prefs, /api/prefs/speak-now (30-min window). Phone: Soundbox & privacy screen, Home status card + private messages; Soundbox page chip (🔒/🔊). Scan screen: per-row keep/drop, editable names, one-tap overcharge fix, "Galat hai · Scan again". Demo reset restores a fresh, not-activated merchant with default privacy; phone clears plan state. tests/privacy_test.py ALL PASS; demo_flow, smoke ALL PASS; evals 39/39.

