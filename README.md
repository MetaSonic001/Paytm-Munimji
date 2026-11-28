# Munimji: an AI cash-flow manager on the Paytm Soundbox

> **Paytm sees the payment. Munimji sees the month.**
> *"Munimji: aapki dukaan ka hisaab, aapki bhasha mein."*

**Paytm Build for India AI Hackathon · Mumbai · Track 3: Autonomous AI Teammates** (also fits Track 1, Merchant Growth AI)

Munimji tells a small shopkeeper, in their own language, that money will run short **before** it happens, and then fixes it with their permission: it collects udhaar (customer credit) via Paytm links, re-times supplier payments, and only as a last resort shows a right-sized loan from Paytm's lending partners. Paytm and its lenders get a console with explainable merchant-health diagnoses and human-approval cases.

*How we got here:* our first idea was an early-warning tool for Paytm's risk team. It could only see Paytm's slice of a shop's money and acted *on* the merchant from the back office. Munimji is the improved version: it works *for* the merchant, sees all of their money with consent, and acts before the risk exists.

---

## 1. The problem

**Rahul Sharma runs Rahul General Stores in Borivali West, Mumbai.**
- Every day ₹12–19k comes in through his Paytm QR, a PhonePe QR, card and cash.
- ₹950 goes out automatically as his Paytm loan repayment.
- Shop rent of ₹18,000 is due on 1 Dec, the dairy's ₹8,990 on 2 Dec, and the distributor's ₹28,214 on 3 Dec.
- Five regular customers owe him ₹8,500, written in his notebook.

Nobody tells Rahul that **Thursday 3 Dec he will be ~₹11,500 short (85% chance)**. He finds out when the distributor refuses stock or the repayment bounces. Then he borrows from a moneylender or misses an instalment.

Small shops rarely fail for lack of profit. **They fail when cash arrives on the wrong day.** Big companies have a CFO for this; Rahul has a notebook.

### Why Paytm, why now (sources in `data/research/facts.csv`)
| Fact | Value | Source |
|---|---|---|
| Paytm Soundbox / subscription merchants | **1.64 crore** (+27 lakh YoY) | Paytm Q2 FY27 earnings release |
| Financial-services distribution revenue | **₹912 cr/qtr, +49%**, 34% of revenue | Paytm Q2 FY27 |
| Merchant loans from repeat borrowers | **>50%** | Paytm Q2 FY27 |
| Default-loss-guarantee (DLG) cost | **"will increase materially from Q3 FY 2027"** | Paytm Q2 FY27 |
| RBI cap on DLG | **5%** of portfolio | RBI Digital Lending Directions 2025 |
| Paytm's own promise | "a CFO to manage cash flow… for every merchant" | Paytm Q2 FY27 |
| Kirana stores in India | **1.4 crore**; 91% of grocery | PIB via KPMG; RedSeer |
| MSMEs that ever had formal credit | **41%** | SIDBI–CIBIL MSME Pulse Jul 2026 |
| MSME credit gap | **₹30 lakh crore** | SIDBI |
| Micro-business delinquency (90+ DPD) | **2.2%, +90 bps** | CIBIL–NSIC Jun 2026 |
| Paytm's UPI share | **~8%** (PhonePe 45%, GPay 32%) | NPCI, Oct 2026 |
| UPI + Aadhaar share at semi-urban/rural stores | **61%**, the rest is cash/other | PayNearby 2026 |
| Account Aggregator | **310M+** linked accounts, 500M+ consents | Sahamati, Sep 2026 |
| Competitor gap | Razorpay's cash-flow agent is for *online* businesses | Razorpay Agent Studio, Mar 2026 |

**Paytm's blind spot:** with ~8% UPI share and a lot of cash, Paytm sees only part of a merchant's money. In our demo, Paytm alone sees **35%** of Rahul's money; with consent, Munimji sees **100%**.

---

## 2. What Munimji does (the demo flow)
1. **Activate:** language → **where Munimji may talk** (app only, or app + Soundbox with "Munimji time", default before opening and after closing) → consent. Bank via Account Aggregator lifts coverage from 35% to 70%.
   - **Soundbox privacy:** during shop hours the Soundbox never says amounts or customer names. A udhaar payment is announced like any Paytm payment ("₹2,400 received"); who paid and the cash-gap update go privately to the phone. "Speak now" opens a 30-minute window when the shop is empty.
2. **Scan the distributor bill** (a real handwritten bill): 8 items, ₹28,214, every line and the total checked; no due date written, so 5-day credit (3 Dec) is assumed and shown for confirmation. **A Thursday shortfall appears: ~₹11,493, 85% chance.**
3. **Scan the khata** (a real handwritten Devanagari page): two readers (OCRia-nano-1 + Qwen vision) get every amount, see that 2 struck-off rows are paid, and land on ₹8,500 open, matching the balance Rahul wrote. Names are matched to his known customers; unsure ones turn yellow.
4. **Speak cash:** "Aaj 4200 cash aaya, 1500 doodhwale ko diya". Coverage reaches 100%.
5. **Forecast + "Kyun?":** 14-day band from Chronos-2; the gap's drivers are computed, not written by AI.
6. **Plan (non-loan first):** collect udhaar via links, split the distributor payment. *"No loan needed"* (rule R4).
7. **Approve:** LangGraph resumes from the approval interrupt and executes the tools.
8. **A judge pays a link** on their own phone (QR on the Soundbox standee). The Soundbox announces *"पेटीएम पर ₹2,400 प्राप्त हुए"* and Munimji updates the gap.
9. **Merchant Health console (for Paytm risk ops and lending partners):** a book of 1,206 merchants and 408 loans (₹6.5 Cr outstanding). The overview shows sales by channel, exposure at risk and missed repayments; the **worklist** ranks the 401 merchants that need a human by priority and routes each to a team (lender review, cash-flow plan, device service, QR re-engagement, credit offer); two-thirds need no action. Each merchant has a 360 view with SHAP reasons and a responsible-lending check (**"Munimji says no"** to an over-leveraged ₹1 lakh loan). Plus lender reviews, model quality and an audit log of every agent tool call. The book is a calibrated sandbox, badged as such.

---

## 3. Measured results (synthetic, calibrated data, labelled as such everywhere)
| What | Result |
|---|---|
| 14-day forecast error, 9 backtests | **Chronos-2 + covariates 18.9% MAPE** vs 28.0% without covariates vs 38.1% seasonal-naive; ~0.4 s/forecast on CPU |
| Diagnosis accuracy, 300 held-out merchants | **LightGBM 91.7%** vs 45.3% for a depth-4 decision tree → LightGBM + SHAP reasons |
| Khata extraction, 2 real handwritten pages | **Amounts 13/13, paid (struck-off) rows 13/13, both page balances exact** (₹8,500 and ₹6,350; on page 2 a Devanagari १,३०० misread as 9,300 is fixed by checking against the written balance and flagged). Names: page 2 5/6, page 1 2–3/7 (hard handwriting); every wrong name is flagged yellow for the merchant |
| Local GPU OCR alternative (PaddleOCR-VL-1.6, 1B, `tests/paddle_vl_eval.py`, RTX 3050 4 GB) | **Rejected**: fits (1.9 GB VRAM) but 25–174 s per page, looped and read 0/7 amounts on khata page 1, no struck-off detection, misread the handwritten bill total. Current readers: 2–4 s and exact amounts |
| Bill extraction, 3 real photos (`tests/ocr_eval.py`) | **All exact**: handwritten Shree Ganesh (8 lines, ₹28,214, no due date → 5-day credit assumed), printed Om Sai GST invoice (4 lines + ₹140 GST = ₹8,990, due date read), handwritten Jai Bhavani (**planted 48 × 14 = 762 overcharge caught**). ~2–4 s per scan |
| Voice: speech → answer text (Whisper + deterministic brain) | **0.2–0.5 s** for common questions; speech starts ~0.9 s later (streamed Edge TTS). Open questions via the agent: ~2–7 s |
| Answer evals (39 cases: Hindi, Marathi, Hinglish, English, what-ifs, 6 attacks) | **39/39 pass**: intent 100%, correct numbers 100%, **no invented ₹ 100%**, language 100%, 6/6 attacks blocked, 97% deterministic (p50 11 ms) |
| Simulated A/B (assumptions shown in console) | Missed repayments **51.9% → 9.7%**; 33% of gaps closed with no new loan |

---

## 3b. "Suno Munimji": a Jarvis for the shop
- **Wake word:** say *"Suno Munimji"* or *"Hey Munimji"* near the Soundbox (page `/soundbox` → *Enable hands-free*).
  - The browser detects speech (voice-activity detection), Whisper transcribes the segment, and anything without the wake word is ignored.
  - On "Munimji" alone it replies *"जी, बोलिए?"* and stays awake for 12 s. "Hey Munimji, kal ki bikri kitni hui?" is answered in one go.
  - The mic pauses while Munimji speaks, so it doesn't hear itself.
- **The app** uses tap-to-talk: tap once, speak, and Munimji detects the end of your turn (about 1.2 s of quiet), or tap again to stop. No press-and-hold. Same brain; no battery-draining always-on phone mic.
- **Deterministic brain first** (`backend/app/services/intent.py`), in this order:
  1. **Guard:** prompt-injection, OTP/PIN requests and "send money by voice" are refused with safe templates.
  2. **Wake word.**
  3. **Keyword rules** across Hindi, Marathi, Hinglish and English, in Devanagari or Roman script, with spoken numbers ("chaar hazaar do sau" → 4200).
  4. **Answer templates filled only from tool data.**
- **Unclear speech:** the LLM only *normalises* it into English, then the same rules answer. Only truly open questions reach the agent, and R8 still strips any number not returned by a tool.
- **Intents covered:** shortfall, udhaar (total / per customer), sales, balance, upcoming payments, loan cost or refusal (with KFS numbers), plan options, briefing, cash logging, **CFO advice ("koi salah do")**, **what-if ("agar Arif ne paise de diye to?", "supplier ko Saturday ko dun to?")**, reminders (approval only).
- **Evals:** `backend/tests/evals.py` scores every answer for intent, number correctness against ground truth, faithfulness (every ₹ must exist in tool data), language and latency. Report in `data/evals/report.md` and in the console's *Impact & evidence* tab.
- **Production path:** an on-device wake-word model (e.g. openWakeWord) on the Soundbox, so audio leaves the device only after "Munimji".

## 3c. What's real, and what's simulated (be honest on stage)
| Real | Simulated (calibrated) |
|---|---|
| Mumbai weather (Open-Meteo), 2025–26 festival calendar, 24 cited facts, AA/UPI/RBI rules, models (Chronos-2, LightGBM, Whisper, OCR), the payment → ledger → forecast loop | 1,206 merchants' daily money flows; Rahul's balances and payables; lender products (fictional); the A/B impact simulation |
- Calibration targets: UPI merchant ticket ~₹592 and 86% under ₹500, UPI+Aadhaar share at small stores 61%, micro delinquency ~2.2%. Assumptions without a public source (e.g. udhaar share of kirana sales) are flagged in `data/calibration/params.csv`.
- **The forecast backtest is on simulated data.** It proves the pipeline and the value of covariates, not real-world accuracy. Real accuracy needs a pilot on Paytm data.

## 3d. Rural, low literacy and low network
- **Simple for the merchant.** The merchant never sees the console, MCP or SHAP; those are for Paytm and lenders. Their whole experience is one spoken alert, one "Haan, karo", and asking questions aloud. Nothing needs to be read: the Soundbox speaks, and the app uses large numbers in Hindi.
- **Their own language.** The merchant picks it at activation.
  - Whisper is forced to that language (tested: Gujarati and Tamil transcribed in native script, answered in that language, numbers unchanged).
  - Hindi, Marathi, Hinglish and English are answered by rules in under 0.5 s; other languages take ~3–5 s because of a translation step.
  - Production path for more languages and dialects: Indic ASR (AI4Bharat IndicConformer, Sarvam).
- **Bad network** (design, partly built):
  1. Payment announcements stay exactly as today on the device; Munimji never sits in that path.
  2. Forecasts run on Paytm's servers overnight. The briefing is a few hundred bytes of text, pushed and cached on the device (built: answers are tiny; audio is cached and streamed).
  3. If a voice question can't reach the server, the Soundbox plays the last cached briefing with its time ("kal raat ka hisaab").
  4. Stale data is never presented as fresh (built: the stale-bank guard).
  5. Feature-phone fallback: missed-call IVR or SMS for "aaj ka hisaab".
- **Production Soundbox:** an on-device wake-word model (openWakeWord-class, a few MB), so audio leaves the device only after "Munimji", saving data and protecting privacy.

## 4. Architecture

```
 Expo app (merchant)      Next.js web: /soundbox  /pay/[id]  /console
        │                         │ WebSocket events + REST
        └──────────────┬──────────┘
                FastAPI (one process, :8000)
   ┌───────────────────┼─────────────────────────────────────────────┐
   │ LangGraph loop: money map → forecast → diagnose → plan → policy │
   │   → interrupt(approval) → execute → verify                      │
   │ Conversational agent (LangGraph ReAct) ── MCP client ──┐        │
   │ Voice: Groq Whisper → LLM translate-in (EN) → answer   │        │
   │        → LLM translate-out → Edge TTS                  │        │
   │ OCR: OCRia-nano-1 (CPU) + Qwen vision → reconcile      │        │
   │ Forecast: Chronos-2 + covariates → Monte Carlo         │        │
   │ Diagnosis: rules + LightGBM + SHAP                     │        │
   │ RAG: bge-small (fastembed) + pgvector                  │        │
   │ Policy engine R1–R9 (deterministic)                    │        │
   └───────────────────┬────────────────────────────────────┘        │
        MCP server /mcp/ (official SDK, Streamable HTTP, 15 tools) ◄─┘
                     │
        Postgres 16 + pgvector (embedded via pgserver, no Docker)
```

**Adoption by Paytm:** every MCP tool maps 1:1 to an existing Paytm/partner API (settlements, Account Aggregator FIU, lender offers/KFS, payment links, Soundbox push). Swap the mock implementations in `backend/app/tools.py` for real calls; the agents, policy and UI stay the same. Any MCP client (Paytm's own agents, MCP Inspector, Claude Desktop) can use the server.

### Guardrails (deterministic, `backend/app/services/policy.py`)
- **R1:** no money movement without the merchant's approval token. Enforced *inside* the MCP tools.
- **R2:** no messages 7 pm–8 am; one reminder per customer every 3 days.
- **R3:** credit only if coverage ≥ 60% and repayments ≤ 35% of low-case income.
- **R4:** non-loan steps first.
- **R5:** restructuring goes to a human at the lender.
- **R6:** KFS and ≥1-day cooling-off before any loan.
- **R7:** bank data only with AA consent.
- **R8:** every ₹ the AI says must come from a tool. Unsupported sentences are removed.
- **R9:** no adverse action by AI.

### Tech stack (open source / open weights)
| Layer | Choice |
|---|---|
| Mobile | Expo SDK 58 (React Native), expo-router, react-native-svg, expo-audio, expo-image-picker |
| Web | Next.js 16 + Tailwind 4 |
| Backend | FastAPI, psycopg 3, **pgserver** (Postgres 16 + pgvector 0.6, no Docker) |
| Agents | LangGraph 1.x, langchain-mcp-adapters, **MCP Python SDK** (FastMCP, stateless Streamable HTTP) |
| LLM | **openai/gpt-oss-120b** (agent), **gpt-oss-20b** (translation) on Groq, both open weights, reasoning effort "low" |
| Vision | **Qwen 3.8 27B** (open weights) on Groq as the second khata reader |
| OCR | **OCRia-nano-1** via LiteParse (CPU). **PaddleOCR PP-OCRv5** (Apache-2.0) switchable via `OCR_ENGINE=paddle`, the recommended production path because OCRia's licence needs a commercial agreement at Paytm scale. OXR-1.0 tested and rejected (needs ≥24 GB GPU). |
| Speech | **Whisper large-v3-turbo** (Groq), **Edge TTS** (hi/mr/en… voices) |
| Forecast | **Chronos-2** (Amazon, 120M) with festival/salary/weekday/rain covariates; statsforecast-style seasonal baseline |
| ML | LightGBM + SHAP |
| RAG | fastembed `BAAI/bge-small-en-v1.5` + pgvector |
| Future | AI4Bharat (IndicConformer, Indic Parler-TTS), Sarvam models, NPCI UPI Reserve Pay for supplier autopay |

---

## 5. Run it

**Prerequisites:** Python 3.12, Node 20+, Expo Go (SDK 58) on your phone, laptop and phone on the same Wi-Fi.

```powershell
# one time
cd backend; py -3.12 -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt
$env:PYTHONPATH="."; .\.venv\Scripts\python -m data_gen.generate --merchants 1200 --seed 42
.\.venv\Scripts\python -m data_gen.seed          # load DB, train diagnosis, RAG, backtest (~1.5 min)
cd ..\web; npm install; cd ..\mobile; npm install
```

1. Put your Groq key in `.env` (`GROQ_API_KEY=`). No IP address to set: the laptop's address is detected automatically on any Wi-Fi or phone hotspot.
2. Start the three parts, each in its own terminal:
   - Backend: `cd backend; python app.py` (port 8000; any Python works, it switches to `.venv` itself and prints the phone URLs)
   - Website: `cd web; bun dev` (or `npm run dev`; port 3000)
   - App: `cd mobile; npx expo start --lan` (port 8081)

   Or run `./start-all.ps1`, which opens all three.
3. Windows Firewall: allow Python and Node on private networks (ports 8000, 3000, 8081).
4. Phone: open Expo Go and scan the QR in the Expo window. Laptop: open `http://localhost:3000/soundbox` and click **Power on**. Second screen: `http://localhost:3000/console`. The laptop, your phone and judges' phones must be on the same Wi-Fi or hotspot.

**Tests:**
- `backend/tests/smoke_test.py`: full demo flow plus a real MCP client session (all pass).
- `backend/tests/evals.py`: 39 voice-answer evals (39/39 pass).
- `backend/tests/demo_flow_test.py`: the exact stage demo (what-ifs, udhaar-only approval, gap shrinking per payment, stale-bank failure mode): all pass.
- `backend/tests/groq_test.py`: OCR structuring, agent and voice clips.

**MCP Inspector:** `npx @modelcontextprotocol/inspector`, then Streamable HTTP `http://localhost:8000/mcp/` with header `Authorization: Bearer munimji-demo-token`.

---

## 6. Demo runbook (8 minutes): full script with what to say in [DEMO_SCRIPT.md](DEMO_SCRIPT.md)
Before starting: long-press the footer on the app's Home screen (or `POST /api/demo/reset`). Soundbox powered on, console open, speaker connected.

| Time | Do | Say |
|---|---|---|
| 0:00 | Soundbox **🎙 Munimji** button (briefing) | "This message doesn't exist today." |
| 0:45 | 3 numbers: 1.4 cr kiranas · 41% have credit · DLG rising | "Cash arrives on the wrong day." |
| 1:30 | App → **Activate Munimji** → consent → **35% → 70%** | "Paytm saw only its own QR." |
| 2:30 | **Scan bill** (handwritten Shree Ganesh bill) → *Totals add up* → red card *गुरुवार ~₹11,493 kam* | "The bill was the missing piece." |
| 3:15 | **Scan khata** (handwritten page) → 5 open, ₹8,500, struck-off rows paid | "Real Hindi handwriting." |
| 3:45 | Say **"Suno Munimji"** to the Soundbox → *"जी, बोलिए?"* → "aaj 4200 cash aaya, 1500 doodhwale ko diya" → coverage 100% | Jarvis for the shop, in Hindi, under a second |
| 4:15 | **Munimji tab**: chart + **Kyun?** | "Every number computed, not written by AI." |
| 4:45 | **Make a plan** → tick only *Collect udhaar* → **Haan, karo** | "No loan needed first." |
| 5:30 | Judge scans the **QR on the Soundbox standee** → pays → Soundbox speaks | The wow moment |
| 6:15 | Console: Worklist → Rajesh (merchant 360, SHAP) → responsible-lending check (blocked) → Lender reviews → approve | Restraint + human decisions |
| 7:15 | Impact tab + close | "Paytm sees the payment. Munimji sees the month." |

**Fallbacks:**
- No internet: use cached TTS. Typed Bolo works if voice fails.
- If OCR struggles on a live photo, tap the sample images.
- "Simulate a ₹100 walk-in payment" under the Soundbox fires an announcement.

---

## 7. Likely questions
- **"Paytm already predicts delinquency."** Yes, inside its risk team. Munimji is the merchant-facing CFO Paytm promised, and it sees money Paytm can't (other UPI, cash, payables).
- **"Will merchants share bank data?"** AA is consent-based (310M+ linked accounts). The value exchange is explicit: better forecasts and safer, cheaper offers. Coverage is always shown.
- **"Isn't this pushing loans?"** Non-loan steps first; credit only within R3; we demo the AI refusing.
- **"LLM hallucinating money?"** Numbers only come from tools. R8 strips unsupported sentences, and drivers are computed.
- **"Cost at 1.6 crore merchants?"** Daily CPU forecasts (0.4 s), small open models on demand, cached audio.
- **"Is the data real?"**
  - Weather is real (Open-Meteo).
  - Facts are sourced.
  - Merchants are simulated, calibrated to public numbers (assumptions in `data/calibration/params.csv`).
  - Bank statements follow the ReBIT AA schema.
  - No Paytm private data is used.

---

## 8. Repo map
```
backend/   FastAPI app (app/), tools + MCP server, services (forecast, diagnosis, policy, planner, ocr, voice, rag, llm),
           data_gen/ (simulator, enrich, seed), tests/ (incl. ocr_eval.py)
data/docs/ Real photos only: 2 handwritten khata pages, 3 bills (handwritten, printed GST, handwritten with a planted error)
web/       Next.js: /soundbox, /pay/[id], /console
mobile/    Expo app: Home, Munimji, Udhaar, Bolo, onboard, scan
data/      facts, calendar, weather, calibration, lending, docs (khata/bills), rag, voice, generated/
context/   project context files (overview, architecture, UI, standards, progress)
MUNIMJI_PLAN.md   full pitch & product plan
```

*Prototype for the Paytm Build for India AI Hackathon. Not affiliated with or endorsed by Paytm. All merchant data is synthetic. Lender names are fictional.*
