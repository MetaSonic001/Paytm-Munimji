# Munimji: product, pitch and plan

> **Munimji is an AI CFO on the Paytm Soundbox.** It tells a small shopkeeper, in their own language, that money will run short *before* it happens, then fixes it with their OK: udhaar first, supplier timing second, a right-sized loan last. It never talks about the merchant's money in front of customers.
>
> **In finance terms:** Munimji is **agentic working capital management (WCM)** for micro-merchants.
> - It runs a probabilistic 14-day **cash-flow forecast** to find the **liquidity gap**.
> - It closes the gap in a fixed order:
>   1. **receivables collection** (lowering DSO);
>   2. **payables re-timing** (raising DPO);
>   3. **cash-flow-based lending** sized to **debt-service capacity**.
> - Every action needs human-in-the-loop approval.
>
> All terms are defined in the glossary in [README.md §13](README.md#13-glossary).
>
> **Tagline:** *"Paytm sees the payment. Munimji sees the month."*
> **Hindi hook:** *"Munimji: aapki dukaan ka hisaab, aapki bhasha mein."*

**Event:** Paytm Build for India AI Hackathon, Mumbai, 29 Nov 2026 · **Track 3: Autonomous AI Teammates** (also fits Track 1, Merchant Growth AI).

This is the single source for the story, the numbers and the answers. How to run it: [README.md](README.md). What to do and say on stage: [DEMO_SCRIPT.md](DEMO_SCRIPT.md). Every statistic below is sourced in `data/research/facts.csv` and §17; every demo number is measured on the running prototype.

---

## Contents
1. The pitch (30 s, 2 min)
2. The problem, with numbers
3. Why we built it (motivation and the pivot)
4. What Munimji offers
5. Paytm today vs Munimji vs others
6. Why Paytm wins
7. How it works: the merchant's journey and the live shop day
8. Architecture and data flow
9. The AI parts, and why each was chosen
10. Guardrails and compliance
11. Measured results
12. What's real and what's simulated
13. Rural, low literacy, low network
14. Roadmap
15. FAQ
16. Numbers to memorise
17. Sources

(Glossary of finance, lending and AI terms: [README.md §13](README.md#13-glossary).)

---

## 1. The pitch

### 30 seconds
> "Rahul runs a kirana in Borivali. Every Paytm Soundbox tells him *₹100 received*. Nothing tells him that next Thursday he'll be **₹11,408 short**, with rent, the dairy and his distributor all due the same week. He finds out when the distributor refuses stock. Small shops don't fail for lack of profit; they fail when cash arrives on the wrong day. **Munimji** is a CFO on the Soundbox. With his consent it sees all of his money, not just Paytm's 35%; it warns him days ahead in Hindi, and it fixes the gap with his OK: collect udhaar through Paytm links first, move a supplier payment, and only then a small, affordable loan. Paytm sees the payment. Munimji sees the month."

### 2 minutes (problem → solution → proof → business)
1. **The moment (15 s).** Soundbox: *"पेटीएम पर ₹100 प्राप्त हुए."* "This is what every Soundbox says today. It tells Rahul what happened. Nobody tells him what's about to happen."
2. **The problem (20 s).** India has 1.4 crore kiranas; only 41% of MSMEs have ever had formal credit; micro-business delinquency is up 90 bps to 2.2%. Paytm lends to these shops and its own default-loss-guarantee cost "will increase materially from Q3 FY27". Yet Paytm sees only its own QR: about 8% of UPI nationally, and **35% of Rahul's money** in our demo.
3. **The solution (40 s).** Munimji activates in Rahul's language and asks where it may speak. With Account Aggregator consent it sees PhonePe, GPay and card money (35% → 70%); he says his cash aloud (→ 100%), photographs his handwritten khata and his distributor's bill. Chronos-2 forecasts 14 days: **Thursday ₹11,408 short, 86% chance**, with the reasons computed, not written by AI. The plan: collect ₹5,100 of udhaar via Paytm links, split the distributor bill, and only a ₹5,000 seven-day loan as a cushion. Rahul says *"Haan, karo."*
4. **The proof (30 s).** A judge scans the standee QR and pays on their own phone. The Soundbox says only the amount; Rahul's phone privately says *Ramesh ji's udhaar came in, Thursday's gap is now ₹9,008*. Fridge breaks? Rain alert? Wedding order? Every event moves the forecast in a second.
5. **Why Paytm (15 s).** Fewer defaults on loans Paytm guarantees, more right-sized loans, udhaar collected on Paytm rails, and a reason for 1.64 crore Soundbox merchants to stay. Every tool is an MCP tool that maps 1:1 to an existing Paytm or partner API. "Paytm sees the payment. **Munimji sees the month.**"

### The technical version (for judges from finance or AI)
> "Kirana failure is a **working-capital** problem, not a profitability problem. The **cash conversion cycle** breaks when **receivables** (udhaar) sit in a notebook and **payables** bunch up in one week.
>
> Munimji does **agentic working capital management**:
> - a zero-shot **time-series foundation model** (Chronos-2) with festival, salary and rain **covariates**;
> - a **Monte Carlo** simulation over known payables and the daily **EDI**, which gives a **probabilistic** shortfall: 86% on Thursday;
> - a **deterministic policy engine** that ranks collections, then payables re-timing, then a **cash-flow-based** loan capped by **FOIR**;
> - a **human-in-the-loop** approval (a LangGraph interrupt);
> - tools exposed over **MCP**, so Paytm can swap mocks for real APIs.
>
> Data comes in through the RBI **Account Aggregator** framework with a revocable **consent artefact**.
>
> For Paytm it's an **early warning system** that lowers **DLG** losses and improves **underwriting** coverage from 35% to 100%."

### One-liners for the room
- "Kiranas don't have a profit problem; they have a working-capital problem."
- "A CFO for every merchant": Paytm's own promise in its Q2 FY27 earnings release. We built it.
- "Loans last, and sometimes Munimji says no."
- "It never says money or names aloud in front of customers."
- "Every rupee it speaks comes from a tool. It cannot invent a number."

---

## 2. The problem, with numbers

### The merchant (human version)
**Rahul Sharma, Rahul General Stores, Borivali West, Mumbai.**
- ₹12–19k a day comes in through his Paytm QR, a PhonePe QR, card and cash.
- ₹950 a day leaves automatically as his Paytm loan repayment (EDI).
- Rent ₹18,000 is due 1 Dec, the dairy ₹8,990 on 2 Dec, the distributor ₹28,214 on 3 Dec (a handwritten bill with no due date; 5-day credit assumed).
- Five regular customers owe him ₹8,500, written in a notebook.
- It's the post-Diwali dip.

Nobody tells him that **Thursday 3 Dec he'll be ₹11,408 short (86% chance; bad case ~₹20,400)**. He finds out when the distributor refuses stock or the EDI bounces. Then it's a moneylender at 5–10% a month, or a missed instalment on his credit record. Big companies have a CFO for this; Rahul has a notebook.

### Paytm (business version)
| Fact | Value | Why it matters |
|---|---|---|
| Soundbox / subscription merchants | **1.64 crore**, +27 lakh YoY | The distribution: Munimji ships as a software update |
| Financial-services distribution revenue | **₹912 cr/qtr, +49% YoY, 34% of revenue** | Lending is Paytm's growth engine |
| Merchant loans from repeat borrowers | **>50%** | A merchant who stays healthy borrows again |
| Default Loss Guarantee cost | **"will increase materially from Q3 FY 2027"** | Paytm now shares the default risk (RBI cap 5% of portfolio) |
| Paytm's own promise | **"a CFO to manage cash flow… for every merchant"** | Not shipped; Munimji is it |
| Paytm's UPI share | **~8%** (PhonePe 45%, GPay 32%), Oct 2026 | Paytm sees a slice of each shop's money |

### The country
| Fact | Value |
|---|---|
| Kirana stores | **1.4 crore**, ~91% of grocery retail |
| MSMEs that ever had formal credit | **41%** |
| MSME credit gap | **₹30 lakh crore** (micro ~₹9 lakh crore) |
| Micro-business delinquency (90+ DPD) | **2.2%, +90 bps** |
| UPI + Aadhaar share at semi-urban/rural stores | **61%**; the rest is cash and other modes |
| Top-10 districts' share of UPI volume | **25.2% → 17.4%**: growth is in smaller towns, in Indian languages |
| Average UPI merchant payment / share under ₹500 | **₹592 / 86%** |
| Account Aggregator | **310M+ linked accounts, 500M+ consents** |

### In finance terms
Rahul is profitable. His trouble is the **cash conversion cycle**, the time cash is stuck before it comes back (CCC = inventory days + DSO − DPO):
- **Receivables:** ₹8,500 of udhaar has no due date and no reminder.
- **Payables:** rent, dairy and the distributor fall due in one 3-day window.
- **Fixed daily obligation:** the ₹950 EDI comes out every day.

**Working capital management** is the discipline of managing exactly this. Large firms have a treasury team for it; micro-merchants have nothing.

### Problem statement (slide)
> **India's 1.4 crore kiranas don't fail for lack of profit. They fail when cash arrives on the wrong day. Paytm lends to them and now shares their default risk, but sees only part of their money, and only after trouble starts. There is no CFO for the small merchant.**

---

## 3. Why we built it

**Motivation.** Payments are solved in India; working capital isn't. A shopkeeper can take a UPI payment in a second but can't see next week. The tools that exist look backwards ("you sold ₹9,400 yesterday") or push credit. We wanted the opposite: an assistant that looks forward, fixes the problem with the merchant's own money first, and speaks the merchant's language, out loud, on a device already on the counter.

**The pivot.** Our first idea, *Relay*, was an early-warning tool for Paytm's risk team. Pressure-testing it showed two flaws:
1. It saw only Paytm's slice of the money, so a dip on Paytm might just be a customer paying by PhonePe.
2. It acted *on* the merchant from the back office, and Paytm already predicts delinquency internally.

So we moved the same engine one step earlier and into the merchant's hands.

| | Relay (v1) | Munimji (v2) |
|---|---|---|
| Serves | Paytm risk ops, lenders | The merchant first; the lender console kept |
| Sees | Paytm payments only | Paytm + other UPI/card/bank (AA) + cash (voice) + khata and bills (camera) |
| Acts | After behaviour deteriorates | Before a shortfall exists |
| Tone | "We noticed your sales dropped…" | "Guruvaar ko ₹11,408 kam padenge. 3 tareeke hain." |
| Paytm gets | Fewer defaults | Fewer defaults **and** more good loans, collections volume, retention |

*"Relay watched the merchant. Munimji works for the merchant, and Relay is its brain."*

---

## 4. What Munimji offers

### For the merchant (app + Soundbox)
| Feature | What it does |
|---|---|
| **Activation and consent** | Language (हिंदी / मराठी / English), where Munimji may speak (app only, or app + Soundbox at chosen "Munimji time"), Account Aggregator bank consent. A coverage meter shows how much of the money Munimji can see: **35% → 70% → 100%**. |
| **Locked until activated** | Before consent the app shows only what Paytm already shows (Paytm QR sales). Forecast, plan, udhaar, voice, scan and tips are locked in the app and refused by the server. |
| **Scan the khata** | A photo of a handwritten Devanagari udhaar page → two readers (OCRia-nano-1 + Qwen vision) reconcile → open entries; struck-off rows = paid; the total is checked against the balance written on the page; unsure names turn yellow. |
| **Scan supplier bills** | Every line checked (qty × rate), GST and total checked; overcharges caught; missing due dates assumed and shown for confirmation. |
| **Say the cash** | "Aaj 4200 cash aaya, 1500 doodhwale ko diya" → cash ledger. Spoken numbers in Hindi/Marathi understood ("chaar hazaar do sau"). |
| **14-day forecast** | Chronos-2 with festival, salary-week, weekday and rain covariates, Monte Carlo over payables and EDI → a risk calendar with chance of running short per day and the worst day of the stretch. |
| **"Kyun?" (why)** | The gap broken into named drivers (rent, distributor, slower post-Diwali sales), computed, never written by an LLM. |
| **Plan and approve** | Ranked options with ₹ impact: collect udhaar, split or move a supplier payment, and only then the shortest affordable loan. What-if line: "if ₹5,100 of udhaar comes in, Thursday drops to ₹6,308." The merchant ticks what he wants and says *"Haan, karo"*. |
| **Udhaar links any day** | "Send Paytm links now" sends polite links in the merchant's name, after a confirm; quiet hours and one reminder per customer per 3 days. |
| **Hisaab** | Sales by channel for 7/30/90 days with a live "Aaj" (today) bar, best and slow weekdays, salary-week lift, week-on-week change. |
| **Salah (tips)** | Every suggestion with its reason and one action: collect udhaar, move a payable, prepare for a festival or rain, use the Paytm QR more, log cash, and a loan warning only when the non-loan steps won't cover the bad case. |
| **Suniye (listen)** | A button on every screen: Munimji reads that screen aloud in the merchant's language, from fixed templates over computed numbers. For merchants who can't or don't want to read. |
| **"Suno Munimji"** | Hands-free wake word on the Soundbox; tap-to-talk in the app. Answers in under a second for common questions: shortfall, udhaar per customer, sales, balance, payments due, loan cost, advice, what-ifs ("agar Arif ne paise de diye to?"). |
| **Soundbox privacy** | During shop hours the Soundbox never says amounts beyond the normal payment announcement, or any customer's name. A udhaar payment sounds like any payment; who paid and the new gap go privately to the phone. "Speak now" opens 30 minutes when the shop is empty. |
| **Live today card** | "Aaj abhi tak · LIVE": today's sales and the last payments, updating as customers pay. |

### For the merchant's customers
- A **Scan & Pay** QR on the Soundbox standee and **payment links** for udhaar that open on any phone and any UPI app (sandbox: no PIN, no money moves).

### For Paytm risk ops and lending partners: the Merchant Health console
- **Overview:** a book of 1,206 merchants and 408 loans (₹6.5 Cr outstanding): sales by channel, exposure at risk, missed repayments.
- **Worklist:** the 401 merchants that need a human, ranked P1–P3 and routed to a team (lender review, cash-flow plan, device service, QR re-engagement, credit offer). Two-thirds of the book needs no action.
- **Merchant 360:** channels, repayment strip, diagnosis with SHAP reasons, Munimji activity, and a responsible-lending check that **refuses** an over-leveraged ₹1 lakh loan.
- **Lender reviews** with an evidence pack and a human decision; **model quality**; an **audit log** of every agent tool call.

### For Paytm's engineers
- An **MCP server** (official SDK, Streamable HTTP, 15 tools) where each tool maps to an existing Paytm or partner API. Any MCP client (Paytm's own agents, MCP Inspector, Claude Desktop) can use it.

---

## 5. Paytm today vs Munimji vs others

| | Paytm today | Munimji adds |
|---|---|---|
| **Soundbox** | Payment announcements; the AI Soundbox (Oct 2025) answers questions about Paytm payments and gives business summaries in 11 languages; a live transaction count on newer models | Looks **forward** 14 days, plans and acts with approval, and knows when it's allowed to speak in front of customers |
| **Money it sees** | Paytm QR (all UPI apps can pay it; ~35% of Rahul's money) | With AA consent, voice and scans: other UPI QRs, card, bank, cash, paper khata, supplier bills (70–100%) |
| **Udhaar** | Business Khata: manual entries, reminders, payment links | Reads the handwritten page, ranks who to ask by the cash gap, sends only after "Haan, karo" |
| **Loans** | Partner loans offered in the app | Loans **last**; picks the shortest product that fits; refuses unaffordable credit; early warning for lenders |
| **Language** | App mostly English; AI Soundbox speaks 11 languages | Whole app in Hindi/Marathi/English; every screen readable aloud |
| **Settlement** | T+1 with an instant option | Settlement timing is one more input to the forecast |

| Others | What they do | Why it isn't this |
|---|---|---|
| Razorpay Agent Studio cash-flow forecaster (Mar 2026) | Shortfall alerts for **online** businesses on dashboards and WhatsApp | Offline kiranas, by voice, on a device in the shop: Paytm's turf |
| Digital khata apps | Record udhaar and send reminders | Backward-looking ledgers; no forecast, no plan, no bank view |
| Lender and fintech credit assistants | Help merchants get or manage loans | Start from the loan; Munimji starts from the cash gap and often ends with *no* loan |
| Consumer assistants (e.g. Ask Google Pay) | Spending insights for individuals | Not a merchant's working capital |

**The short version:** others record the past or sell credit. Munimji forecasts the next two weeks, fixes the gap with the merchant's own money first, and does it out loud, in his language, on hardware already on 1.64 crore counters.

---

## 6. Why Paytm wins

1. **Fewer defaults on loans Paytm guarantees.** Paytm bears up to 5% first loss under DLG and says the cost will rise materially. Warning a merchant a week before an EDI bounces is cheaper than collecting after. Every **0.5 pp** of defaults prevented on a ~₹6,700 cr/yr merchant-loan floor (last public quarterly disbursal ₹1,671 cr, Q4 FY24) is **~₹33 cr/yr** of losses avoided (illustrative).
2. **More, better loans.** Right-sized, well-timed offers to merchants who can repay: a ₹5,000 seven-day loan for a cushion, a ₹50,000 stock-up loan for a wedding order. Repeat borrowers are already >50%; a healthy merchant borrows again.
3. **Better underwriting data, by consent.** AA plus voice and scans turn a 35% view into 70–100%. Credit decisions on whole-business cash flow, not one QR.
4. **New volume on Paytm rails.** Udhaar collected through Paytm links is new digital GMV. If 1 lakh merchants (0.6% of the base) collect ₹10,000/month that way, that's **~₹1,200 cr/yr** (illustrative).
5. **Retention and subscription.** The Soundbox becomes the merchant's daily habit (a morning briefing, a weekly plan), not just a speaker. A Pro tier (₹49–99/month) is something to test, not promise.
6. **The CFO promise, delivered.** It's in Paytm's own earnings release; Munimji is a working version on Paytm's own rails.
7. **A moat competitors can't copy quickly.** PhonePe and GPay have more UPI share; Paytm has the device on the counter and the lending stack. Munimji turns that into the place the merchant's money is *managed*.
8. **Paytm Intelligence (Pi).** The console and MCP tools can be offered to lending partners as a service.
9. **Easy adoption.** Swap the mock implementations in `backend/app/tools.py` for real calls; the agents, policy and UI stay the same. It runs on open-weight models (Paytm already runs AI on Groq, and says it builds its own models rather than renting intelligence).

---

## 7. How it works

### The merchant's journey (the 8-minute demo)
1. **Before activation**: the app shows only Paytm QR sales (₹790 this morning). Everything else is locked.
2. **Activate**: हिंदी → where Munimji may speak → AA consent → coverage **35% → 70%**. Money now ₹16,170.
3. **Scan the distributor bill** (real handwritten photo): 8 lines, ₹28,214, totals add up, due date assumed 3 Dec → red card: **Thursday ₹11,408 short, 86%**.
4. **Scan the khata** (real handwritten Devanagari page): 5 open, ₹8,500, matches the written balance; struck-off rows paid.
5. **Say the cash** → coverage 100%.
6. **Forecast + Kyun?** → drivers computed.
7. **Plan**: udhaar ₹5,100 (→ ₹6,308), split the distributor ₹14,000 to Saturday (still keeps ₹5,722), Chhota Credit ₹5,000 / 7 days only for the bad case. Tick udhaar → *"Haan, karo"*.
8. **A judge pays a link** on their phone → Soundbox: *"पेटीएम पर ₹2,400 प्राप्त हुए"* → phone privately: Ramesh ji paid, gap ₹11,408 → ₹9,008.
9. **Console**: worklist → merchant 360 → responsible-lending check says no → lender review → audit log.

### The live shop day (not a happy path)
Reset puts Rahul at **10:30 am, Sat 28 Nov**. The shop opened at 8, so ~₹2,170 has already come in. Each event below goes through the same path as a real payment (ledger → balance → forecast → Soundbox → phone → console), triggered from `localhost:3000/demo` or a judge's own phone:

| Event | Result |
|---|---|
| A customer scans **Scan & Pay**, picks any UPI app | Soundbox announces, the phone's live card updates, Thursday's gap shrinks by the amount |
| Morning rush | 8 payments in 20 s; the Soundbox counter and Hisaab's Aaj bar climb |
| A PhonePe payment or a cash sale | Visible only after bank consent or a voice log: the coverage story made concrete |
| Fridge repair ₹6,500 | Gap ₹11,408 → ₹17,908, private alert on the phone |
| IMD heavy-rain alert | Next two days' sales −32% / −22%, ⚠ on the calendar, gap grows ~₹8,000 |
| New udhaar given | Receivables grow, cash today shrinks |
| Customer pays a udhaar link | Amount-only announcement; name and new gap private |
| **Wedding order** ₹72,000 (₹52,000 stock due Fri, caterer pays Mon) | Gap ~₹57,900 → plan adds a **Festival Stock-up Loan ₹50,000 / 45 days**, prepayable when the caterer pays: good business that needs three days of working capital |
| Send udhaar links on a safe week | 5 links; a second send the same day is held (3-day rule) |

---

## 8. Architecture and data flow

```
 Merchant phone (Expo app)    Laptop / Soundbox (Next.js)              Customer phone
 Home · Munimji · Hisaab ·    /soundbox  standee, Scan & Pay QR,       /q   Scan & Pay checkout
 Udhaar · Bolo · Salah ·               wake word, announcements       /pay/[id]  udhaar link
 scan · onboard               /console   Merchant Health (Paytm, lenders)
                              /demo      presenter: live-day events
            │                        │  REST + WebSocket events          │
            └────────────────────────┼───────────────────────────────────┘
                         FastAPI, one process (:8000)
 ┌───────────────────────────────────┼──────────────────────────────────────────────┐
 │ Live ledger (live.py): record() is the one path for money in/out                │
 │   → balance → forecast recomputed → Soundbox (amount only) → phone (private)     │
 │ LangGraph loop: money map → forecast → diagnose → plan → policy                  │
 │   → interrupt(approval) → execute tools → verify                                 │
 │ Forecast: Chronos-2 + covariates → Monte Carlo over payables, EDI, live alerts   │
 │ Voice: Whisper → guard → wake word → rule-based intents → templates → Edge TTS   │
 │        (LLM only to normalise unclear speech; open questions → ReAct agent)      │
 │ OCR: OCRia-nano-1 (CPU) + Qwen vision → reconcile → checks → merchant confirms   │
 │ Insights, tips, Suniye narration: deterministic templates in hi / mr / en        │
 │ Diagnosis: rules + LightGBM + SHAP · RAG: bge-small + pgvector                   │
 │ Policy engine R1–R9 (deterministic) · approval tokens                            │
 └───────────────────────────────────┬──────────────────────────────────────────────┘
          MCP server /mcp/ (official SDK, Streamable HTTP, 15 tools) ◄── any MCP client
                                     │
          Postgres 16 + pgvector (embedded via pgserver, no Docker)
```

### One payment, end to end
1. A judge scans the standee QR → `/q` → amount → picks PhonePe → "pays" (sandbox).
2. `POST /api/live/qr-pay` → `live.record()` writes `live_txns`, updates the bank balance.
3. The forecast is recomputed; gap before/after is attached to the event.
4. WebSocket events: `txn` → Soundbox announces *"पेटीएम पर ₹350 प्राप्त हुए"* and bumps its count; the phone refreshes its live card, Hisaab and the gap; `munimji_note` (private) on big changes; `alert` if a new gap appears; the console's live panel updates.

### One plan, end to end
1. `POST /api/plan` → LangGraph computes options; the planner ranks non-loan first and picks the shortest allowed loan product that fits the amount.
2. The policy engine checks R3/R4/R6; the graph pauses at an approval interrupt.
3. The merchant approves → an approval token is issued (R1) → MCP tools run (payment links, supplier reschedule) → each call is logged → the verify step re-forecasts.

### Storage
Postgres: merchants, daily sales, AA-format bank transactions, cash ledger, payables, udhaar, loans, lender products, consents, payment links, live transactions, actions, events, diagnoses, RAG chunks (vector). Files: `data/` (facts, calendar, weather, documents), cached TTS audio.

---

## 9. The AI parts, and why each was chosen

| Part | Choice | Why | Rejected |
|---|---|---|---|
| Forecast | **Chronos-2** (Amazon, 120M, CPU ~0.4 s) + covariates, Monte Carlo | Native known-future covariates (festivals, salary week, rain); 18.9% MAPE vs 38.1% seasonal-naive | TimesFM-3 (non-commercial weights); Chronos-Bolt kept as a light fallback |
| Diagnosis | Rules + **LightGBM** + SHAP | 91.7% vs 45.3% for a depth-4 tree; every diagnosis shows its top reasons | TabPFN-2.5 (non-commercial weights) |
| Khata OCR | **OCRia-nano-1** (CPU) + **Qwen vision** two-reader reconcile | Exact amounts on real handwriting; checks against the written balance | PaddleOCR-VL-1.6 on a 4 GB GPU (25–174 s/page, 0/7 amounts on page 1); OXR-1.0 (needs ≥24 GB) |
| Bill OCR | OCRia + structured JSON + arithmetic checks | All 3 real bills exact, planted overcharge caught | — |
| Speech | **Whisper large-v3-turbo** (Groq), forced to the merchant's language | Hindi/Marathi/Hinglish; native-script Gujarati and Tamil tested | — |
| Answers | **Deterministic intent rules + templates** first; LLM normalises unclear speech; **gpt-oss-120b** ReAct agent only for open questions | 0.2–0.5 s, numbers can't be invented, 97% of eval answers need no LLM | LLM-first answers (slow, hallucination risk) |
| Voice out | **Edge TTS**, streamed and cached | Natural Hindi/Marathi voices, ~0.9 s to first sound | — |
| Screen narration (Suniye), tips | Fixed templates over computed numbers, in 3 languages | Same reason: no invented numbers, instant | — |
| RAG | fastembed bge-small + pgvector | Loan terms, RBI rules, FAQ | — |
| Orchestration | **LangGraph** with an approval interrupt; **MCP** for every tool | Human-in-the-loop by construction; Paytm-adoptable tools | — |

### 9b. How the key techniques work (plain language, with Rahul's numbers)

**Working capital management (WCM): the three levers.** Working capital is the money tied up in running the shop day to day: cash, plus money customers owe (receivables), minus money owed to suppliers (payables). A shop runs short when payables fall due before receivables and sales come in. Munimji pulls three levers, in this order:
1. **Bring money in sooner (lower DSO, days sales outstanding).** Collect udhaar via Paytm links. Rahul's ₹8,500 of udhaar sits in a notebook with no due date. If ₹5,100 of it comes in, Thursday's gap falls from ₹11,408 to ₹6,308.
2. **Send money out later (raise DPO, days payables outstanding).** Split or move a supplier payment. Paying ₹14,000 of the distributor's ₹28,214 on Saturday instead of Thursday moves that outflow past the tight days.
3. **Borrow only the remainder (a bridge loan).** The loan covers a timing gap until known money arrives. It's sized to the gap and capped by what Rahul can repay.

Cash conversion cycle (CCC) = days of inventory + DSO − DPO. Levers 1 and 2 shorten it, so less of the merchant's own cash is stuck.

**Probabilistic forecast and quantiles (P10 / P50 / P90).** A normal forecast gives one number ("₹14,000 on Monday"). A probabilistic forecast gives a range with odds:
- **P10:** a slow day; there's a 10% chance sales are lower than this.
- **P50:** the middle; half the time lower, half higher.
- **P90:** a good day; only 10% of days beat it.

The band on the chart is P10 to P90. Decisions use the low side (P20), so Munimji plans for a slow week, not an average one.

**Chronos-2: a time-series foundation model.**
- **What it is:** a forecasting model (Amazon, 120M parameters) pre-trained on a huge variety of time series, the way a language model is pre-trained on text. It learned what weekly cycles, festival spikes and slow months tend to look like.
- **Zero-shot:** it forecasts Rahul's shop without being trained on Rahul. We give it his past 18 months of daily sales and it returns quantiles for the next 14 days. No per-merchant training means it scales to 1.64 crore merchants, at ~0.4 s each on a CPU.
- **Covariates:** extra inputs that help explain the series and are known in advance: festival days, salary week (1st–7th), weekday, rain. The model sees how sales moved with them in the past and uses their future values. With covariates the error was 18.9%; without them, 28.0%.
- **Live adjustment:** the model's output is then adjusted for what is known today:
  - only the rest of today is still expected;
  - an IMD rain alert scales the next two days down;
  - a confirmed order payment is added on its day.

**Monte Carlo simulation: how "86% chance" is calculated.** A Monte Carlo simulation answers a question that's hard to calculate directly ("what's the chance Rahul's balance goes below zero on Thursday?"). It plays out the future many times with realistic randomness and counts the outcomes. Munimji does this:
1. **Start** from today's money (bank + cash in hand).
2. **Simulate a fortnight.** For each of the 14 days, draw a sales figure at random from Chronos-2's forecast range for that day: usually near P50, sometimes near P10 or P90. The draws are linked, so a slow fortnight tends to stay slow (one shared "how good is this fortnight" factor plus day-to-day noise).
3. **Subtract known outflows** on their dates: rent ₹18,000 on 1 Dec, dairy ₹8,990 on 2 Dec, distributor ₹28,214 on 3 Dec, ₹950 EDI every day, daily restock. Add known inflows, such as a caterer's payment.
4. **Track the balance** day by day for that simulated fortnight.
5. **Repeat 2,000 times.** This gives 2,000 possible fortnights.
6. **Count.** If 1,720 of the 2,000 fortnights go below zero on Thursday, the chance of running short is 1,720 ÷ 2,000 = **86%**. 
   - **Headline gap:** the middle (median) Thursday balance across all 2,000 runs is −₹11,408, so the gap is **₹11,408**.
   - **Bad case:** the balance that only 1 in 5 runs is worse than (the 20th percentile), about **−₹20,400**. The plan covers this case, not just the typical one.
7. **Pick the headline day:**
   - start from the first day with a ≥60% chance;
   - while the chance stays ≥50%, keep looking for the day with the lowest median balance.

   A small earlier dip can't hide the real problem on Thursday.

**Uncertainty is honest.** When Munimji sees less of the money (low coverage) or bank data is stale, the forecast range is widened before simulating, so the odds get more cautious, not more confident.

**MAPE and backtesting: how we know the forecast is decent.**
- **Backtest:** pretend it's an earlier date, forecast the next 14 days using only data up to then, and compare with what actually happened. We did this 9 times.
- **MAPE (mean absolute percentage error):** the average of |actual − forecast| ÷ actual. 18.9% means the forecast is off by about a fifth on a typical day.
- **Baseline:** the seasonal-naive forecast, "same as the same weekday last week", scored 38.1%. Beating a simple baseline is the credibility test.
- Honest caveat: this is on simulated data. It proves the pipeline works; real accuracy needs a pilot on Paytm data.

**LightGBM + SHAP: diagnosing merchants for the console.**
- **LightGBM** is a gradient-boosted decision-tree model. It builds hundreds of small decision trees, each one correcting the previous ones' mistakes. It is fast, works on tabular data and needs little tuning. It sorts merchants into what is going on: seasonal dip, rain shock, QR diversion, device offline, genuine decline, growth. Accuracy: 91.7%, vs 45.3% for a single depth-4 decision tree.
- **SHAP** (SHapley Additive exPlanations, from game theory) splits one prediction into how much each input pushed it, so every diagnosis comes with its top reasons. For example: "Paytm share −28%, bank total −2%, other UPI +31% → payments moved to another QR, not distress".
- Clear-cut cases are decided by transparent rules first; the model handles the ambiguous ones.

**Two-reader OCR reconcile: reading a handwritten khata.** OCR (optical character recognition) turns an image into text; a VLM (vision-language model) reads an image and answers in structured form. Munimji reads the page in three steps:
1. **Two independent readers:** OCRia-nano-1 on the CPU, and Qwen vision.
2. **Reconcile:** where they agree, accept; where they differ, use checks to decide:
   - a struck-off row means paid;
   - amounts must add up to the balance written on the page;
   - names are matched to the merchant's known customers.

   Example: a Devanagari १,३०० read as 9,300 breaks the balance, so it is corrected to 1,300 and flagged.
3. **The merchant confirms.** Anything uncertain turns yellow; nothing is saved until he says "Sahi hai".

**Grounding: why the AI can't invent a rupee.** A hallucination is an AI stating something untrue. Munimji avoids it by construction:
- **Templates first.** Voice questions go through rules that detect the intent (shortfall, udhaar, sales…) in Hindi, Marathi, Hinglish or English. The answer is a fixed template filled with numbers from tools. 97% of eval answers never touch an LLM.
- **LLM as translator only.** When speech is unclear, the LLM only rewrites it into plain English, then the same rules answer.
- **Number check on open answers.** For open questions an agent answers, then rule R8 checks every ₹ amount against what the tools returned. Sentences with unsupported numbers are removed.
- **Results:** 39/39 evals, 0 invented numbers.

**Human-in-the-loop: the LangGraph interrupt and approval token.**
- **The pause:** the plan is a LangGraph graph (money map → forecast → diagnose → plan → policy). At the approval step it **interrupts**: it saves its state and waits.
- **The approval:** when Rahul says "Haan, karo", the app issues a one-time **approval token** for exactly the actions he ticked, and the graph resumes.
- **The check:** the money-moving tools themselves verify the token (rule R1). Even a buggy or tricked agent can't send a link or move a payment without it.

**Debt-service check (FOIR) before any loan.** FOIR (fixed obligations to income ratio) is the share of income already promised to repayments. Munimji runs two checks:
1. **Coverage:** Munimji must see at least 60% of the merchant's money.
2. **Repayments:** existing + new daily repayments must stay ≤ 35% of **low-case (P20)** daily income.

It then picks the **shortest** allowed product that fits the amount: a ₹5,000 seven-day loan for a cushion, a ₹50,000 forty-five-day stock-up loan for a wedding order. In the console it refuses a ₹1 lakh loan that would take 41% of a slow day's income.

**MCP (Model Context Protocol): how Paytm would plug it in.** MCP is an open standard for giving AI agents tools: like a USB port for data and actions. Each Munimji capability is an MCP tool: read settlements, read the AA bank statement, get lender offers and KFS, create a payment link, push to the Soundbox. Today they are mocks. Paytm replaces each with a call to its real API, and the agents, policy and UI don't change. Any MCP client, including Paytm's own agents, can use the same tools.

**RAG (retrieval-augmented generation).** Before answering a question about loan terms or RBI rules, Munimji searches a small library (loan product sheets, RBI rules summary, FAQ) and answers from the passages it finds, instead of from the model's memory. The search uses embeddings (bge-small), which turn text into vectors so similar meanings sit close together, stored in pgvector.

**Account Aggregator (AA): how bank data is shared.** AA is RBI's consent framework for sharing financial data:
1. The merchant approves a **consent artefact**: what data, for what purpose, for how long.
2. The bank (the **FIP**, financial information provider) sends the statement to the app (the **FIU**, financial information user) through a licensed aggregator that can't read the data.
3. Consent can be revoked any time.

This is how Munimji sees PhonePe and GPay payments that land in Rahul's bank, lifting coverage from 35% to 70%.

Production path: PaddleOCR PP-OCRv5 (Apache-2.0) is switchable via `OCR_ENGINE=paddle`, since OCRia's licence needs a commercial agreement at Paytm scale. Indic ASR/TTS (AI4Bharat, Sarvam) for more languages and dialects.

---

## 10. Guardrails and compliance

| Rule | What it does |
|---|---|
| **R1** | No money movement without the merchant's approval token; enforced *inside* the MCP tools |
| **R2** | No customer messages 7 pm–8 am; one reminder per customer every 3 days |
| **R3** | Credit only if coverage ≥ 60% and repayments ≤ 35% of low-case income |
| **R4** | Non-loan steps first |
| **R5** | Restructuring goes to a human at the lender |
| **R6** | Key Fact Statement and ≥1-day cooling-off before any loan |
| **R7** | Bank data only with Account Aggregator consent |
| **R8** | Every ₹ the AI says must come from a tool; unsupported sentences are removed |
| **R9** | No adverse action by AI |

Plus: AI never sanctions or auto-takes a loan; the lender is named in every offer; DPDP-style purpose-specific, revocable consent; voice can ask and propose, but money moves only on the phone; prompt-injection, OTP/PIN and "send money by voice" requests are refused (6/6 attack evals); Soundbox privacy rules; sandbox payments never create a real UPI intent or ask for a PIN.

---

## 11. Measured results (synthetic, calibrated data, labelled as such everywhere)

| What | Result |
|---|---|
| 14-day forecast, 9 backtests | **Chronos-2 + covariates 18.9% MAPE** vs 28.0% without covariates vs 38.1% seasonal-naive; ~0.4 s per forecast on CPU |
| Diagnosis, 300 held-out merchants | **LightGBM 91.7%** vs 45.3% (depth-4 tree) |
| Khata, 2 real handwritten pages | **Amounts 13/13, struck-off rows 13/13, both balances exact**; a misread १,३०० fixed by checking the written balance and flagged; every uncertain name flagged yellow |
| Bills, 3 real photos | **All exact**, including a planted 48 × 14 = ₹762 overcharge caught; ~2–4 s per scan |
| Voice latency | **0.2–0.5 s** to answer text for common questions; speech ~0.9 s later; open questions 2–7 s |
| Answer evals (39 cases, 4 languages, what-ifs, 6 attacks) | **39/39**: intent, numbers and language 100%, **no invented ₹ 100%**, 6/6 attacks blocked |
| Live demo tests | 16/16 (QR payment, consent visibility, expense, rain, wedding loan choice, udhaar links, rush) |
| Simulated A/B | Missed repayments **51.9% → 9.7%**; **33% of gaps closed with no new loan** |

---

## 12. What's real and what's simulated

| Real | Simulated (calibrated) |
|---|---|
| The 5 documents (2 khata pages, 3 bills) are real photos; Mumbai weather (Open-Meteo); the 2025–26 festival calendar; 24 cited facts; AA/UPI/RBI rules; the models; the payment → ledger → forecast loop | 1,206 merchants' daily money; Rahul's balances, payables and customers; lender products (fictional names); the A/B simulation; sandbox payments |

- **Simulation design:** behaviour, not random numbers. Footfall ~ Poisson(base × weekday × month × festival × salary-week × weather × trend), ticket ~ LogNormal per category, pay mode per persona, udhaar ~ Bernoulli. Bank statements follow the **ReBIT AA** schema. 1 Jun 2025 → 28 Nov 2026, so a previous Diwali is learned before Diwali 2026.
- **Calibrated to:** ₹592 average UPI merchant ticket and 86% under ₹500, 61% UPI+Aadhaar at small stores, ~2.2% micro delinquency, >50% repeat borrowers. Assumptions without a public source (e.g. udhaar share of kirana sales) are flagged in `data/calibration/params.csv`.
- **The backtest proves the pipeline**, not real-world accuracy. That needs a pilot on Paytm data. No Paytm private data was used.

---

## 13. Rural, low literacy, low network

- **Nothing needs to be read.** One spoken alert, one "Haan, karo", and questions asked aloud. Suniye reads any screen. The console, MCP and SHAP are for Paytm and lenders, never the merchant.
- **Their own language**, chosen at activation, drives the app, the voice and the Soundbox. Hindi, Marathi, Hinglish and English are answered by rules in under 0.5 s; other languages via a translation step (~3–5 s).
- **Bad network:** payment announcements stay on the device exactly as today; forecasts run on Paytm's servers overnight; the briefing is a few hundred bytes, pushed and cached; if a question can't reach the server, the Soundbox plays the last cached briefing with its time; stale bank data is never shown as fresh. Feature-phone fallback: missed-call IVR or SMS.
- **On-device wake word** (openWakeWord-class, a few MB) in production, so audio leaves the Soundbox only after "Munimji".

---

## 14. Roadmap
1. **Pilot** with a few hundred Soundbox merchants on real Paytm + AA data; randomised holdout to measure defaults avoided and udhaar recovered.
2. **UPI Reserve Pay / agentic payments** (NPCI) for supplier payments within merchant-set limits.
3. **Indic ASR/TTS** (AI4Bharat IndicConformer, Indic Parler-TTS, Sarvam) for dialects; on-device wake word.
4. **Inventory and GST invoicing** from voice; reorder suggestions from sales patterns.
5. **Lender console as a service** via Paytm Intelligence (Pi).
6. **IVR / SMS** for merchants without smartphones.

---

## 15. FAQ

**Product**
- **Doesn't Paytm already have an AI Soundbox and a khata?** Yes. The AI Soundbox answers questions about Paytm payments; Business Khata records udhaar. Both look at the past and at Paytm's own QR. Munimji is the layer on top: it sees all the money with consent, forecasts 14 days, plans the fix, acts only on "Haan, karo", and keeps money talk private. It would run on the AI Soundbox and inside Paytm for Business, not replace them.
- **Doesn't Paytm already predict delinquency?** Inside its risk team, yes. Munimji is merchant-facing, consumes risk scores as one input, and sees money Paytm can't (other UPI, cash, payables).
- **Why does anything work before activation?** Only what Paytm already shows: Paytm QR sales. Everything else is locked in the app and refused by the server.
- **Why would a merchant share bank data?** An earlier warning, his own udhaar collected, cheaper and safer help. Coverage is shown honestly; consent is revocable. Even without AA, voice and scans raise coverage.
- **What if he doesn't have a smartphone or can't read?** The Soundbox speaks the briefing and takes questions; Suniye reads any screen; IVR/SMS is on the roadmap.
- **Will udhaar reminders hurt his customer relationships?** They're sent in his name, only after his OK, politely, never 7 pm–8 am, at most once every 3 days per customer.
- **Won't it embarrass him in front of customers?** Money and names are spoken only in his chosen Munimji time; otherwise a neutral line and the details on his phone. A udhaar payment sounds like any other payment.
- **Why not just show top customers so he can give them discounts?** We don't have per-customer data for most sales (cash and other UPI are anonymous), and discounts cost cash, which is the opposite of the problem we're solving.

**AI and trust**
- **What if the LLM makes up a number?** It can't reach the merchant: answers are templates filled from tools; R8 strips any ₹ not returned by a tool; 39/39 evals, zero invented numbers.
- **How accurate is the forecast?** 18.9% MAPE on backtests vs 38.1% for a seasonal baseline. Decisions use the low case, not the average, and bands widen when coverage is low. Real accuracy needs a pilot.
- **Handwriting OCR?** Assistive, not authoritative: two readers, arithmetic and balance checks, yellow flags, and the merchant always confirms.
- **Noisy shops, dialects?** Wake word or tap-to-talk, Whisper forced to his language, spoken-number parsing, read-back before any action; Indic ASR on the roadmap.
- **Voice fraud: someone else talks to the Soundbox?** Voice can ask and propose; money moves only after approval on the merchant's phone. OTP/PIN and "send money" requests are refused.

**Lending and compliance**
- **Isn't this pushing loans?** Non-loan steps first (R4); credit only within R3; in the demo it closes the gap mostly without a loan and **refuses** an over-leveraged one.
- **RBI compliance?** KFS before any loan, ≥1-day cooling-off, lender named, no auto-loans, human approval for restructuring, AA consent artefacts, quiet hours.
- **What about a genuinely failing merchant?** An evidence pack goes to a human at the lender. No adverse action by AI.

**Business and scale**
- **How does Paytm make money?** Fewer DLG losses, more right-sized loans, collections volume on Paytm links, Soundbox retention, possibly a Pro tier, and the console as a service (§6).
- **Cost at 1.64 crore merchants?** Forecasts are a small CPU model run daily (~0.4 s); most answers need no LLM; audio is cached; LLM calls only for open questions.
- **How would Paytm adopt it?** Each MCP tool maps 1:1 to an existing Paytm or partner API (settlements, AA FIU, lender offers/KFS, payment links, Soundbox push). Swap the mocks; agents, policy and UI stay.
- **Why open models?** Cost at scale, data residency, and Paytm's own stance on building its own AI.
- **Razorpay already has a cash-flow forecaster.** For online businesses on dashboards. We serve offline shops by voice, on a device in 1.64 crore shops, wired to EDI and udhaar.

**Demo**
- **Is the data real?** The documents are real photos; weather, festivals and facts are real; the merchant book is a calibrated sandbox, labelled everywhere.
- **Is the payment real?** No: a sandbox checkout. It never asks for a PIN or moves money, but it goes through the same ledger → forecast → Soundbox path a real payment would.
- **Why Track 3?** It decides, takes tool actions, waits for human approval where money moves, and reports measured outcomes in sales (credit) and service (cash-flow help).

---

## 16. Numbers to memorise

| Number | What |
|---|---|
| **₹11,408 · 86% · Thu 3 Dec** | Rahul's gap after the bill and khata |
| **₹6,308 / ₹9,008** | Gap if ₹5,100 udhaar comes in / after Ramesh pays ₹2,400 |
| **35% → 70% → 100%** | What Paytm sees → with AA → with voice |
| **₹16,170** | Rahul's money right now (after activation) |
| **₹50,000 / 45 days** | Stock-up loan for the wedding order (gap ~₹57,900) |
| **1.64 crore** | Paytm Soundbox / subscription merchants |
| **₹912 cr, +49%, 34%** | Financial-services revenue per quarter |
| **>50%** | Merchant loans from repeat borrowers |
| **"materially from Q3 FY27"** | DLG cost rising; RBI cap 5% |
| **~8% / 45% / 32%** | UPI share: Paytm / PhonePe / GPay |
| **1.4 crore · 91%** | Kiranas · their share of grocery |
| **41% · ₹30 lakh cr** | MSMEs ever with formal credit · MSME credit gap |
| **2.2% (+90 bps)** | Micro-business delinquency |
| **61%** | UPI + Aadhaar share at semi-urban/rural stores |
| **310M+** | AA linked accounts |
| **18.9% vs 38.1%** | Forecast MAPE vs baseline |
| **39/39 · 0** | Voice evals passed · invented numbers |
| **51.9% → 9.7%** | Missed repayments, simulated A/B |
| **1,206 · 408 · ₹6.5 Cr · 401** | Console: merchants · loans · outstanding · need a human |

---

## 17. Sources
- Paytm Q2 FY27 Earnings Release: https://paytm.com/document/ir/financial-results/fy2026-27/Paytm-Q2-FY27-Earnings-Release-USD.pdf
- Paytm Q2 FY27 results blog: https://paytm.com/blog/investor-relations/paytm-q2-fy27-results-pat-225-crore-ebitda-rises-90-to-270-crore/
- Paytm Q2 FY27 call transcript (NSE): https://nsearchives.nseindia.com/corporate/PAYTM_30102026193745_SEDisclosureEarningsCallTranscriptFinalQ2FY2027sd.pdf
- Paytm AI Soundbox: https://paytm.com/blog/artificial-intelligence/paytm-ai-soundbox-transforming-small-business-operations-india/
- Soundbox with live transaction count: https://paytm.com/blog/payments/paytm-launches-mahakumbh-soundbox-with-digital-screen-for-instant-payment-alerts-and-live-transaction-count
- Paytm merchant UPI setup (any UPI app, settlement): https://paytm.com/blog/payments/upi/setup-merchant-upi-on-paytm
- Paytm All-in-One QR: https://yourstory.com/2020/01/paytm-qr-code-launch-rupay-support
- "Not renting intelligence": https://www.adgully.com/post/24011/we-are-not-renting-intelligence-vijay-shekhar-sharma-on-paytms-homegrown-ai-bet
- Paytm Intelligence (Pi): https://www.freepressjournal.in/business/paytm-bets-big-on-ai-plans-to-offer-ai-agents-to-banks-and-insurers-in-india-and-uae
- Paytm Agentic AI Card Checkout (MCP): https://paytm.com/blog/payment-gateway/paytm-payment-gateway-launches-agentic-ai-card-checkout/
- Paytm AI on Groq: https://analyticsindiamag.com/ai-news-updates/paytms-ai-workloads-now-powered-by-groq/
- UPI market share Oct 2026: https://lapaasvoice.com/navi-crosses-5-upi-market-share-as-phonepe-google-pay-slip-in-october
- Q4 FY24 merchant loans: https://inc42.com/?p=458350
- RBI Digital Lending Directions 2025: https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=12848
- RBI DLG FAQ: https://rbi.org.in/scripts/FAQDisplay.aspx?Id=168
- Razorpay Agent Studio: https://razorpay.com/blog/agent-studio-ai-agents-by-razorpay
- BharatPe credit coach: https://yourstory.com/2026/09/bharatpe-launches-agentic-ai-credit-coach-gff
- Ask Google Pay: https://www.businesstoday.in/technology/news/story/google-pay-introduces-ai-powered-ask-google-pay-track-spending-understand-sips-and-access-more-credit-546164-2026-07-30
- NPCI agentic payments / Reserve Pay: https://inc42.com/buzz/npci-to-launch-agentic-payments-on-upi-report/
- SIDBI MSME Pulse Jul 2026: https://www.sidbi.in/head/uploads/msmepluse_documents/MSME_Pulse_Digital_Report_July_2026.pdf
- SIDBI annual report (credit gap): https://www.sidbi.in/uploads/announcements/Approved_SIDBI_Annual_Report_F_2026_Part_I.pdf
- CIBIL–NSIC micro credit: https://www.nationpress.com/business/micro-business-credit-swells-to-indian-rupee296-lakh-crore
- KPMG retail Q1FY27 (1.4 cr kiranas): https://assets.kpmg.com/content/dam/kpmgsites/in/pdf/2026/09/the-indian-retail-sector-q1fy27.pdf
- Kiranas' grocery share (RedSeer): https://www.tribuneindia.com/news/business/indias-mass-grocery-continues-to-rely-on-kiranas-report/
- PayNearby 61%: https://cxotoday.com/media-coverage/upi-and-aadhaar-banking-account-for-61-of-transactions-at-semi-urban-and-rural-msme-retail-stores/
- UPI geography / P2M share: https://www.outlookbusiness.com/news/from-cash-to-qr-codes-how-upi-rewired-indias-spending-habits
- Worldline ticket size: https://www.newkerala.com/news/a/india-emerges-as-micro-payments-economy-upi-hits-228-235.htm
- IIMB CDPG (86% < ₹500): https://www.iimb.ac.in/cdpg/pdf/digital-public-infrastructure-truly-scalable.pdf
- Sahamati AA stats: https://sahamati.org.in/
- Sahamati FY26 AA lending: https://investmentguruindia.com/newsdetail/india-s-account-aggregator-ecosystem-facilitates-nearly-3-8-crore-financial-services-in-fy26311603
- Chronos-2: https://huggingface.co/amazon/chronos-2 · paper https://arxiv.org/html/2510.15821v1
- OCRia-nano-1: https://www.llamaindex.ai/blog/introducing-ocria-nano-1
- PaddleOCR-VL: https://huggingface.co/PaddlePaddle/PaddleOCR-VL
- OXR-1.0: https://github.com/SoMarkAI/OXR/
- Groq models: https://console.groq.com/docs/models
- MCP spec 2026-07-28: https://blog.modelcontextprotocol.io/posts/2026-07-28/
- edge-tts: https://github.com/rany2/edge-tts
- Indic Parler-TTS: https://huggingface.co/ai4bharat/indic-parler-tts-pretrained

*Prototype for the Paytm Build for India AI Hackathon. Not affiliated with or endorsed by Paytm. All merchant data is synthetic; lender names are fictional.*
