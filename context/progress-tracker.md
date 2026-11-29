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

## Completed (mobile app depth, 28 Nov)

- Reviewed every mobile screen via Expo web screenshots (390 px, before/after); researched Paytm for Business (collections, settlements, insights), Khatabook/OkCredit (reminders, collection), fintech dashboards.
- Backend `GET /api/insights` (`backend/app/insights.py`): visible sales series by channel (hidden channels stay null until consent / cash logging), 7-day KPIs, weekday averages (8 weeks), salary-week lift measured on the shop's own history, 30-day payment mix, payments due in 14 days + daily EDI, and ranked deterministic suggestions (gap, udhaar ageing, big payment, best weekday, festival, salary week, rain, QR mix, cash logging), each with one in-app action.
- Mobile: new **Hisaab** tab (7/30/90-day sales stacked by channel with tap readout, KPI tiles, payment mix, best weekday, payments-due timeline); new **Munimji ki salah** modal; Home header now shows yesterday's sales + change vs same weekday + 14-day sparkline + channel chips (locked until shared), round quick actions, top-2 salah, "Coming up" payments; Munimji forecast now has a 14-day risk calendar, gradient above/below ₹0, value bubble and a per-day breakdown (sales, each payment, rain); Udhaar has ageing bar (0–7/8–14/15+ days), avatars, oldest debt, "Collect with Munimji", paid section. Tab bar label clipping fixed. Shared chart kit `mobile/src/ui/charts.tsx` uses the validated console palette.
- Test `backend/tests/insights_test.py` (11 checks: consent hiding, KPI sums, tips match forecast/udhaar, valid actions): ALL PASS; privacy, demo_flow, smoke still ALL PASS; `tsc --noEmit` clean.
- Demo note: before bank consent the best day reads Friday (Paytm QR only); after consent it is Sunday. Shows why partial data misleads.

## Completed (works for every merchant, 28 Nov)

- Low-literacy / Hindi-only review of the app: most labels were English, charts needed chart-reading, finance terms ("85% chance", "₹11K").
- **Suniye (listen) on every screen:** `GET /api/explain?screen=home|munimji|day|hisaab|udhaar|salah&lang=hi|mr|en` returns a narration built from fixed templates over the screen's own numbers (no LLM) + an Edge TTS stream URL. Mobile `SuniyeButton` + `NarrationHost` (spoken text shown above the tab bar with English underneath). The forecast day panel has its own Suniye for the selected day.
- **App in Hindi, Marathi or English:** `mobile/src/lib/i18n.ts` (~150 keys, plain words, Devanagari dates/weekdays, backend line items translated), header language switch saved via `POST /api/prefs/lang` (also used by Bolo and the briefing). Suggestions now carry `title_l` / `body_l` in all three languages (`backend/app/tips.py`). Reset restores Hindi.
- Considered and not built: a "top customers for discounts" view. There is no per-customer purchase data (only daily totals and a name list), so it would need invented transactions, and discounts cut cash when the product's job is protecting it. With real Paytm payer data, a pilot could add "regular customers" and udhaar reliability instead.
- `insights_test.py` now 34 checks (narrations in 3 languages match the screen numbers, language saved/refused/reset): ALL PASS; privacy, demo_flow, smoke ALL PASS; `tsc` clean.

## Completed (activation gating + positioning, 28 Nov)

- Found: before activation `/api/forecast` returned the bank balance and cash (no consent yet) and the Munimji tab showed a full forecast. Fixed: `tools.is_active()`; before activation `/api/forecast` returns `locked` with no bank/cash/days, `/api/plan` → 409, voice/ask replies "switch Munimji on" (`intent: inactive`), Soundbox briefing silent, insights return no tips/payables/EDI, `/api/explain` asks to activate (Hisaab reads Paytm QR sales only). App: shared `ui/Locked.tsx` on Munimji, Udhaar, Bolo and Scan; Home quick actions show a lock and open onboarding; Hisaab keeps Paytm QR sales with a "this is what Paytm sees today" banner. Console live panel shows "not activated yet".
- Researched Paytm's current offer: AI Soundbox (Oct 2025, 11 languages, answers about Paytm payments/business), Business Khata (udhaar + reminders + payment links), partner loans, Paytm Intelligence (enterprise AI, Oct 2026). Comparison table in `project-overview.md`; pitch line and tough questions updated in `DEMO_SCRIPT.md`.
- Tests: insights test with 8 new pre-activation checks, privacy, demo_flow, smoke (forecast-locked step), evals 39/39: ALL PASS. `tsc` clean (mobile, web).

## Completed (live demo day, 28 Nov)

- Live ledger (`backend/app/live.py`, table `live_txns`): `record()` is the one path for live money: ledger + balance -> forecast recomputed -> Soundbox (Paytm QR payments only, amount only) -> phone (`txn`, private `munimji_note`, `alert` when a gap appears) -> console. Reset seeds this morning's sales (8:00–10:30, ~14% of an expected day) and a shop clock starting 10:30.
- Forecast: `live_adjust` (only the rest of today is still expected; live alerts such as IMD rain scale expected sales; known order payments from `expected_inflows`), shortfall headline = worst day of the first short stretch (a small earlier dip no longer hides Thursday). Planner picks the shortest loan product that fits the amount and passes R3/R4/R6 (e.g. Festival Stock-up Loan for a wedding order).
- APIs: `/api/live/today`, `/api/live/shop`, `/api/live/qr-pay`, `/api/udhaar/remind` (send links any day after the merchant confirms), `/api/scenario/*` (rush, other_qr, cash_sale, expense, udhaar_given, bill, bulk_order, rain, pay_udhaar). `/api/soundbox/test` now records a real walk-in sale.
- Web: `/q` customer checkout (amount → UPI app → success; no PIN, sandbox), `/demo` presenter control (4 acts with what to say, live money/gap/today feed, customer QR), Soundbox standee shows the shop's Scan & Pay QR + real TXN TODAY count.
- Mobile: Home **Aaj abhi tak · LIVE** card (today's sales and last payments), Hisaab live **Aaj** bar, Udhaar **Send Paytm links now** (confirm dialog), forecast day shows order payments and alerts, loan tip in Salah when non-loan steps won't cover the bad case.
- New numbers: money now ₹16,170 after activation (includes this morning's sales), gap ₹11,408 Thu (86%), udhaar what-if → ₹6,308, Ramesh pays → ₹9,008.
- Tests: `live_test.py` 16 checks ALL PASS; insights, privacy, demo_flow, smoke ALL PASS; evals 39/39; mobile + web `tsc` clean.

## Completed (docs refresh, 29 Nov)

- README rewritten: 30-second pitch, problem with sourced stats, motivation, what we offer (merchant, customers, console, MCP), Paytm today vs Munimji vs others, why Paytm benefits, demo flow + live shop day, results, architecture and data flow, run/tests, FAQ, glossary of finance/lending/AI terms (WCM, DSO/DPO, CCC, FOIR, DLG, KFS, AA, MCP, quantiles, MAPE…).
- MUNIMJI_PLAN.md rewritten from the old build plan into the product and pitch document (30 s / 2 min / technical pitch, comparisons, business case, AI choices, guardrails, FAQ, numbers, sources); old team build plan and Sunita persona removed.
- MUNIMJI_PLAN.md §9b explains how each technique works with Rahul's numbers (WCM levers, quantiles, Chronos-2 + covariates, Monte Carlo 2,000 paths → 86%, MAPE/backtest, LightGBM + SHAP, two-reader OCR, grounding/R8, LangGraph interrupt + approval token, FOIR check, MCP, RAG, AA); written from the code in services/forecast.py, diagnosis.py, policy.py.
- DEMO_SCRIPT.md: technical one-liner, pitch lines, more tough questions; probability 86%. mobile/ and web/ READMEs replaced with real ones.

## Completed (setup hardening, 29 Nov)

- `forecast.history()` raises a clear "database is not seeded" error instead of a KeyError on `total_amt`; the API prints a startup warning when the demo merchant has no data.
- README run steps: never demo on public Wi-Fi (use own hotspot, firewall rules on the Private profile only); fresh clones must run `data_gen.seed`.

## Completed (public tunnel access, 29 Nov)

- Backend CORS was already `allow_origins=["*"]`; the real break over a cloudflared tunnel on :3000 was the web calling `https://<tunnel>:8000`. Now `web/lib/api.tsx` uses the page's own origin on any non-local host (localhost / IP / .local keep `host:8000`), and `web/next.config.ts` rewrites `/api`, `/static`, `/ws`, `/mcp` to `BACKEND_URL` (default `http://127.0.0.1:8000`). `allowedDevOrigins` adds `*.trycloudflare.com`, `*.ngrok-free.app`. Soundbox/demo QR and pay links go through `webUrl()` so they point at the tunnel. Verified: REST, WebSocket and TTS stream via :3000; web `tsc` clean. Not yet verified over a live tunnel.

## Completed (teammate: WhatsApp + calls, 29 Nov)

- Bolo/Soundbox udhaar dialog (`dialog.py`): offer after udhaar/shortfall/plan answers, any question about customers (profiles), "sirf do ko" → "which two?", names → links; spoken yes = approval for reminders only (no money moves). Customer questions ("Arif kaun hai?") answered any time.
- Simulated WhatsApp (`whatsapp.py`, web `/chats`): 15 seeded chats, link cards with ticks, paid → payment bubble + "done" + thank-you, replies understood (promise date from the customer's own words, dispute/hardship/stop pause reminders), call summaries in chat.
- Calls (`calls.py`, `converse.py`, web `/calls`): merchant check-in/alert (free/busy → callback, agenda, Q&A, actions), merchant helpline, customer follow-up (negotiation, promise, dispute, hardship, wrong person, escalate), supplier split within mandate, caterer advance (20–50%), customer call-back with message-taking. Policy before dialing, AI + recording disclosure, identity gate, safety filter, R8, consent-before-link, action dedupe, natural Hindi dates with weekday correction. Laptop audio: mic + energy VAD + push-to-talk + typed + AI persona. Twilio transport (`telephony.py`) ready.
- Fixes found while testing: "Arif ko" matched the what-if rule ("if "); LLM weekday errors; actions repeated on goodbye turns; links pushed during hardship (now consent rule); Groq 8K TPM stalls (now switches model instantly); reminder rules now use the shop clock.
- Tests: `calls_whatsapp_test.py` 37 checks ALL PASS (no LLM tokens); live, insights, privacy, smoke, demo_flow ALL PASS; web `tsc` clean. 12+ scripted LLM calls reviewed turn by turn (busy/free merchant, helpline, supplier, caterer, Arif negotiation, hardship, dispute, wrong person, safety baits, customer call-back, AI persona).
- Known: khata OCR still misreads some names (e.g. "Aniruddh Khan"); Rahul corrects them on the review screen, or WhatsApp opens a new chat for the misread name. `evals.py` not re-run (LLM budget).

## Completed (story, Len-Den, phone calls, 29 Nov)

- Onboarding asks shop hours (open/close stepper); `shop.py` stores them, sets the Soundbox talk windows (hour before opening, 90 min after closing), `/api/prefs/hours`, merchant-call policy uses them.
- Udhaar tab → **Len-Den** (Lena hai / Dena hai): manual udhaar (`/api/udhaar/add`, name matched to profiles) and bills (`/api/payables/add`, supplier = splittable), scan buttons for both, bills list with due dates.
- Default demo story on reset (`story.py`): Munimji off; Shree Ganesh bill + khata page 1 (correct names) + Arif's 4-day-old unpaid link; one tap on Activate shows Thursday ₹11,408 (86%). `?mode=blank` for an empty merchant (tests use it). /demo has both reset buttons.
- Voice: "aaj kitni bikri" now answers today's live sales; suggestions/advice answered by rules in ~60–90 ms.
- WhatsApp page rebuilt: WhatsApp Web layout on desktop (icon rail, filter chips, grey headers, bubble tails, SVG ticks, day separators, wallpaper pattern, composer), app layout on phones (green header + tabs, one pane, back arrow, FAB), "typing…".
- Phone calls: Expo `call.tsx` (full-screen ring + vibration, Answer/Decline, hands-free native mic with end-of-speech detection, transcript, End), `CallWatcher` in the root layout, Home buttons (helpline / "Mujhe call karo"), `/calls` "Ring on: laptop | Rahul's phone" with live mirroring; callbacks keep their channel.
- Tests: `story_test.py` 18/18 (incl. a real audio turn through Whisper), `calls_whatsapp_test.py` 37/37, live/insights/privacy/smoke/demo_flow ALL PASS; mobile + web `tsc` clean. The phone call screen is type-checked but was not run on a real phone here.

## Completed (deployed URL, 29 Nov)

- Laptop + Cloudflare Tunnel as the hackathon's deployed URL (ngrok dropped at the user's request). `deploy.ps1`: Expo web export (`experiments.baseUrl: /app`) copied to `web/public/app` (gitignored), `next build` + `next start`, backend if not running, cloudflared quick tunnel by default (URL read from the metrics `/quicktunnel` endpoint on 127.0.0.1:20245) or a named tunnel (`-Tunnel` / `-Hostname`) on an own domain, with a keep-awake request; prints the URL. Next rewrites serve `/app/*` as a single-page app with an `index.html` fallback.
- Mobile `api.ts`: on web, uses `host:8000` locally and the page origin on public hosts; scan/voice/call uploads send real blobs on the web (webm audio goes to Whisper). Landing page `/` lists every surface + a 3-minute try-it path + sandbox note.
- Verified: `/app` deep links, assets, API and WebSocket via :3000; app on `munimji.localhost` uses same-origin proxied API with no console errors; mobile + web `tsc` clean; `next build` OK. Over a live trycloudflare quick tunnel: landing, `/app`, `/api/health` 200; the app loads live data via same-origin API; WebSocket opens. (ngrok was blocked on this network by Fortinet HTTPS inspection; Cloudflare was not.)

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

