# Architecture Context

## Stack

| Layer | Technology | Role |
|---|---|---|
| Mobile | Expo (React Native, expo-router), react-native-svg, expo-image-picker, expo-audio | Merchant app (Paytm for Business look) |
| Web | Next.js (App Router) + Tailwind | `/soundbox`, `/pay/[id]`, `/console` |
| Backend | FastAPI (Python 3.12) | REST + WebSocket, serves everything |
| Tools | Official MCP Python SDK (FastMCP), Streamable HTTP at `/mcp` | All data/actions the agent can use |
| Agent | LangGraph + langchain-mcp-adapters + Groq (`openai/gpt-oss-120b`) | Conversational agent, extraction, translation |
| Voice | Groq Whisper (STT) → deterministic intent router (templates) or LLM English pivot + agent → Edge TTS (streamed) | Multilingual voice |
| Forecast | Chronos-2 (CPU) with covariates + Monte Carlo; seasonal-naive fallback | 14-day cash forecast |
| Diagnosis | Rules + LightGBM + SHAP | Explainable merchant health |
| OCR | Khata: OCRia-nano-1 (CPU) + Qwen 3.8 vision (Groq) two-reader reconcile; Bills: OCRia + gpt-oss JSON; regex fallback; PaddleOCR switchable | Khata / bill extraction |
| RAG | fastembed `BAAI/bge-small-en-v1.5` + pgvector | Loan terms, RBI rules summary, FAQ |
| DB | PostgreSQL 16 + pgvector via pgserver (embedded, no Docker); DATABASE_URL overrides | All state |

## System Boundaries

- `backend/app/` — FastAPI app, routes, websocket hub
- `backend/app/mcp_server.py` — the MCP server (single source of tools)
- `backend/app/services/` — forecast, diagnosis, policy, planner, ocr, voice, rag, llm
- `backend/app/live.py` — live shop day: ledger (`live_txns`), customer QR payments, udhaar reminders, presenter scenarios
- `backend/app/insights.py` (`GET /api/insights`), `tips.py` (trilingual suggestions), `explain.py` (`GET /api/explain`: a screen read aloud) — merchant-facing insights, all deterministic
- `backend/data_gen/` — synthetic data + documents generator, DB seeding
- `data/` — research facts, calendar, weather, docs (khata/bills), RAG corpus, generated CSVs
- `mobile/` — Expo merchant app
- `web/` — Next.js app

## Storage Model

- **Postgres**: merchants, daily sales, AA-format bank txns, cash ledger, payables, udhaar, loans, lender products, consents, payment links, actions, events, diagnoses, rag_chunks (vector).
- **Files**: `data/` (CSV/JSON/images), `backend/static/tts/` (cached MP3).

## Auth and Access Model

- Demo only: a single demo merchant (`M_RAHUL`) and a static bearer token for MCP. Consent is enforced in tools (no active consent → AA tools refuse).

## Invariants

1. The LLM never computes money. All ₹ figures come from deterministic code/tools; outgoing text is checked against tool values.
2. Money-moving tools require an `approval_token` issued by the app's approve endpoint.
3. Non-credit actions are offered before credit; credit is refused when coverage < 0.6 or debt-service > 35% of P20 inflow.
4. No customer messages 19:00–08:00 (simulated clock aware); ≤1 reminder per customer per 3 days.
5. Everything works without a Groq key except voice/LLM features (graceful degrade).
6. Every synthetic number is labelled as simulation in the UI.
7. Insights, suggestions and spoken screen explanations are fixed templates over computed numbers (no LLM), in en / hi / mr. The merchant's language (`state.lang`, `POST /api/prefs/lang`) drives the app labels, Munimji's voice and the Soundbox.
