# Paytm Munimji — Complete Product, Build & Pitch Plan

> **One line:** Munimji is an AI cash-flow manager that lives on the Paytm Soundbox. It tells a shopkeeper, in their own language, that money will run short *before* it happens, and then fixes it with their permission: collecting udhaar, re-timing supplier payments, or arranging the right-sized credit. The Relay engine runs inside it and gives lenders and Paytm an evidence-backed view of every merchant's financial health.
>
> **Tagline:** *"Paytm sees the payment. Munimji sees the month."*
> **Hindi hook (for the Soundbox):** *"Munimji: aapke dukaan ka hisaab, aapki bhasha mein."*

Track: **Track 3, Autonomous AI Teammates** (it acts and delivers measurable outcomes in **sales**, through credit offers, and **service**, through cash-flow help). It also fits Track 1, Merchant Growth AI. Check with the organisers whether you can switch; you don't need to.

Hackathon: Paytm Build for India AI Hackathon, Mumbai, 29 Nov 2026, offline, one day.

---

## 0. Table of contents
1. Relay → Munimji: the story of the pivot
2. Problem statement (with sources)
3. The solution
4. Stakeholders and who uses what
5. Feature list (MVP, demo, stretch)
6. How every known flaw is handled
7. Data: what your friends keep, change and add
8. Making mock data realistic: the simulation design
9. System architecture
10. AI components in detail (forecasting, agents, voice, vision, RAG, MCP, policy)
11. Tech stack (open source first)
12. Repository layout and API contracts
13. Demo script (8 minutes, from zero to outcome)
14. Build plan (team split and timeline)
15. Pitch deck outline
16. Business model and impact maths
17. Q&A: tough questions and answers
18. Numbers to memorise
19. Risks and demo-day fallbacks
20. Sources

---

## 1. Relay → Munimji: the story of the pivot

**If asked "Why aren't you building Relay?":**

> "We *are* building Relay. Relay is still the engine. It detects behaviour change, works out *why*, picks the right action, and verifies the outcome. When we pressure-tested it, two things stood out.
> First, Relay could only see Paytm's slice of a shop's money. In Mumbai and in small towns, a lot is cash or goes through other QR codes, so a dip on Paytm may not be a dip in the business.
> Second, Relay acted *on* the merchant from Paytm's back office, and Paytm already predicts delinquency internally.
> So we moved the same engine one step earlier and put it in the merchant's hands. Munimji is Relay that the merchant *invites in*. Because the merchant shares their bank statement through Account Aggregator, their cash and their khata, Relay finally sees the whole business. And instead of reacting to risk, the merchant avoids it. The lender and Paytm still get the Relay console, now with better data. Same intelligence, earlier, with consent, and with a merchant who wants it."

**One-line version:** *"Relay watched the merchant. Munimji works for the merchant, and Relay is its brain."*

| | Relay (v1) | Munimji (v2, Relay inside) |
|---|---|---|
| Who it serves | Paytm risk/ops, lenders | Merchant first; lender and ops view kept |
| Data it sees | Paytm payments only | Paytm + other UPI/bank (AA) + cash + khata + bills |
| When it acts | After behaviour deteriorates | Before a shortfall exists |
| Tone to merchant | "We noticed your sales dropped…" | "Thursday ko ₹8,000 kam padenge — 3 tareeke hain" |
| Money for Paytm | Fewer defaults | Fewer defaults **and** more loans, collections GMV, retention |
| Overlap with Paytm's ARMS | High | Low (merchant-facing CFO, which Paytm promises but hasn't shipped) |

---

## 2. Problem statement

### 2.1 The merchant's problem (human version)
Sunita runs a kirana in Kurla. Each day ₹8–12k comes in through her Paytm QR, a PhonePe QR, and cash. Each day ₹1,100 goes out automatically as her Paytm loan's daily repayment. Her supplier bill of ₹22,000 is due on the 3rd and her rent of ₹15,000 on the 1st. Nine regular customers owe her ₹14,200 in udhaar, written in a notebook. After Diwali, sales dip. Nobody tells her that **next Thursday she will be ₹8,000 short**. She finds out when the supplier refuses stock or a repayment bounces. Then she borrows from a moneylender at 5–10% a month, or misses an instalment that hurts her credit score.

**Small businesses rarely fail because they are unprofitable. They fail because cash arrives on the wrong day.** Big companies have a CFO for this. Sunita has a notebook.

### 2.2 Paytm's problem (business version)
- Paytm's merchant loan distribution is its fastest-growing monetisation engine. Financial-services distribution revenue was ₹912 cr in Q2 FY27, +49% YoY, **34% of operating revenue**. Repeat borrowers make up >50% of merchant-loan disbursements. *(Paytm Q2 FY27 Earnings Release)*
- Paytm now carries **Default Loss Guarantee (DLG)** exposure: it compensates lenders for defaults, capped at 5% of the portfolio under RBI's Digital Lending Directions 2025. In Paytm's words, DLG costs "will increase materially from Q3 FY 2027" because it resumed DLG with its largest lending partner. *(Q2 FY27 Earnings Release, p.~6; RBI DLG FAQ)*
- Paytm earns **collection bonuses**, and its Q&A credits AI-led insights for growing them. *(Q2 FY27 Earnings Release, Q&A)*
- Paytm promises every merchant **"a CFO to manage cash flow, invoicing, inventory and payments and a CMO to bring in customers"**. *(Q2 FY27 Earnings Release, business model page)* We found **no shipped CFO agent**.
- Competitor **Razorpay** shipped a Cash-flow Forecaster agent in Agent Studio (Mar 2026), with WhatsApp alerts such as "you'll fall short of payroll by Thursday", but for **online** businesses. Nobody serves **offline** shops by voice. That is Paytm's turf: 1.64 cr Soundboxes.
- Paytm's own data blind spot: it sees only its own share of a merchant's money. UPI + Aadhaar payments are 61% of payments at semi-urban/rural stores, so the rest is cash or other methods *(PayNearby 2026)*. Most shops display several QR codes. Paytm's UPI share is ~8% against PhonePe 45% and GPay 32% (Oct 2026).

### 2.3 The country-level problem
- ~7.8–8.7 crore registered MSMEs; **only 41% have ever accessed formal credit** *(SIDBI–TransUnion CIBIL MSME Pulse, Jul 2026)*.
- MSME credit gap ~**₹30 lakh crore**; micro enterprises ~₹9 lakh cr *(SIDBI)*.
- Stress is rising. Micro-business loan delinquency (90+ DPD) rose 90 bps to **2.2%** *(CIBIL–NSIC, Jun 2026)*; micro 91–180 DPD rose from 1.1% to 1.4%, Mar→Apr 2026 *(secondary report, unverified)*.
- **1.4 crore kirana stores** *(PIB, cited by KPMG Q1FY27)*; kiranas hold ~91% of grocery *(RedSeer, Jan 2026)*.
- Growth is moving to smaller towns. The top-10 districts' share of UPI volume fell from 25.2% to 17.4%; P2M is now 64% of UPI volume *(Outlook Business)*. These merchants speak Hindi, Marathi, Bhojpuri… not English.

### 2.4 Problem statement (slide version)
> **India's 1.4 crore kiranas don't fail for lack of profit. They fail when cash arrives on the wrong day. Paytm lends to them, and now shares their default risk, but sees only part of their money and only after trouble starts. There is no CFO for the small merchant.**

---

## 3. The solution: Munimji

**Munimji is an autonomous AI teammate for the merchant's money.** It:
1. **Sees the whole business, with consent.** Paytm payments, plus other UPI and bank credits via **Account Aggregator**, plus **cash** spoken in by voice, plus the **khata and supplier bills** scanned by camera.
2. **Forecasts the next 14 days** of cash in and out, with uncertainty bands, festivals, salary weeks, weather, and the daily loan repayment.
3. **Warns early**, on the Soundbox and in the app, in the merchant's language: *"Guruvaar ko ₹8,000 kam padenge."*
4. **Plans and acts**, with the merchant saying "haan":
   - collects udhaar by sending Paytm payment links to customers who owe money;
   - re-times or splits supplier payments;
   - finds the **right-sized** credit from Paytm's lending partners, showing the Key Fact Statement (KFS) and never auto-taking a loan;
   - before festivals, offers stock-up credit based on last year's sales.
5. **Verifies and learns.** Did the shortfall close? Did the repayment go through? It measures against a control group.
6. **Relay console** for lenders and Paytm ops: portfolio health, the "same signal, different decision" cases, and evidence packs for human decisions such as repayment plans.

**What makes it agentic (Track 3):** it doesn't just answer questions. It decides, takes actions through tools, waits for human approval where money is involved, and reports measured outcomes.

---

## 4. Stakeholders: who uses what, and how they access it

| Stakeholder | Need | What they get | Access surface (demo) |
|---|---|---|---|
| **Merchant** (primary user: kirana, food stall, small retailer) | "Will I have enough money? What should I do?" | Morning voice briefing, shortfall alerts, 1-tap/voice actions, khata scan, forecast | **Soundbox** (voice), **Munimji mobile app** (Expo RN) |
| **Merchant's customers** (udhaar payers) | Easy, polite way to clear dues | Payment link with the itemised amount, in the merchant's name | **Pay page** (Next.js; opens on any phone; mock UPI) |
| **Suppliers / distributors** | Get paid predictably | Scheduled or split payment with a confirmation | Notification (mocked) |
| **Lending partners** (banks/NBFCs on Paytm) | Good loans, early warning, evidence for decisions | Pre-qualified, right-sized leads; Relay alerts; evidence pack; approval workflow | **Relay console** (Next.js) |
| **Paytm risk / ops / collections** | Which merchants need attention, and what action | Risk queue, diagnosis, action log, uplift metrics | **Relay console** |
| **Paytm field sales (FSE)** | Who to visit and why | Device-fix and growth tasks | Relay console task list (stretch) |
| **Paytm leadership** | Is it creating value? | Defaults avoided, loans distributed, collections GMV, retention | **Impact dashboard** page |

---

## 5. Features

### 5.1 MVP (must work live in the demo)
| # | Feature | Where | AI component |
|---|---|---|---|
| F1 | **Consent and Money Map onboarding**: link Paytm, mock AA consent for the bank account, set language. Shows the **coverage meter** ("Munimji sees 78% of your money") | App | Deterministic |
| F2 | **Khata / bill scan**: photo of a handwritten udhaar page or supplier bill → structured entries → merchant confirms | App camera | **Vision-language model OCR** |
| F3 | **Voice cash log**: "Aaj 4,200 cash aaya, 1,500 doodhwale ko diya" → ledger entries | App / Soundbox | **STT + LLM extraction** |
| F4 | **14-day cash-flow forecast** with P10/P50/P90 band and named reasons | App + console | **Time-series foundation model + deterministic payables + Monte Carlo** |
| F5 | **Shortfall alert and plan**: ranked options (collect udhaar, shift supplier, credit) with ₹ impact | App + Soundbox | **Planner agent + policy engine** |
| F6 | **Udhaar collection**: send payment links; live payment → Soundbox announces → forecast updates | Pay page → Soundbox | Tools via **MCP** |
| F7 | **Voice conversation with Munimji** (Hindi / Marathi / Hinglish), push-to-talk | Soundbox / app | **STT → LLM with tools → Edge TTS** |
| F8 | **Responsible credit offer**: right-sized amount, KFS, cooling-off note, explicit approval; the AI says *no* when it would over-leverage | App | Policy engine + **RAG** over product terms |
| F9 | **Relay console**: portfolio, 4 decision cases, evidence pack, human approve/reject | Web | Relay diagnosis + LLM case summary |
| F10 | **Agent trace panel**: live view of the tool calls the agent makes (shows real agency) | Web | MCP/LangGraph events |

### 5.2 Demo-enhancing (build if time allows)
- **Morning briefing** on the Soundbox at shop opening: *"Kal ₹9,400 aaya. Aaj Ramesh ji ka ₹1,200 udhaar due hai. Guruvaar ko dhyan rakhna."*
- **Festival stock-up planner**: "Last Diwali you sold 2.3× in the week before. Want ₹40k stock credit, repaid over 45 days?"
- **Weather-aware forecast**: real Mumbai rainfall reduces footfall for street-food personas.
- **Diversion detector** (Relay): Paytm share falls while the bank total is stable → payments moved to another QR, not distress.
- **Soundbox health**: device silent for 2 days while bank credits continue → raise a device ticket, not a risk flag.
- **Uplift chart**: treated merchants vs control group in the simulation.

### 5.3 Stretch / roadmap (pitch only; don't build)
- **UPI Reserve Pay / UPI Circle** (NPCI's agentic payments): pay suppliers within merchant-set limits without a PIN each time.
- **GST invoicing** from voice; **inventory reorder** suggestions.
- IVR for merchants with feature phones.
- Paytm Pi: offer the Relay console to lenders as a SaaS product.

---

## 6. How every known flaw is handled

| # | Flaw (from our own critique) | Tackled? | How |
|---|---|---|---|
| 1 | **Cash and multiple QRs: Paytm sees only part of the money** | **Yes, by design** | (a) **Account Aggregator** consent pulls the bank statement, so *all* UPI credits (PhonePe/GPay QRs) land in the same account and become visible. AA has 310M+ linked accounts and 500M+ fulfilled consents *(Sahamati, Sep 2026)*. (b) **Voice cash log** at closing time; the Soundbox asks "Aaj cash kitna aaya?" (c) **Khata / bill scan** captures payables and receivables that never touch digital rails. (d) A **coverage score** is shown; the forecast band widens when coverage is low. (e) **Credit is never offered on low-coverage data alone** (policy rule). (f) Incentive: more visibility → better, cheaper offers, so the merchant *wants* to share. |
| 2 | **"Verify" doesn't prove the action worked** | **Yes** | The simulation keeps a **holdout control group** (similar merchants, no intervention). Report **uplift**: shortfall-days avoided, on-time repayment rate, treated vs control. The console shows it. In production: A/B testing with randomised holdout. |
| 3 | **Overlap with Paytm's ARMS / delinquency models** | **Yes, by positioning** | Munimji is merchant-facing (the CFO Paytm promises but hasn't shipped). Relay *consumes* Paytm's existing risk scores as one input through an MCP tool (`get_partner_risk_score`); it doesn't replace them. |
| 4 | **Track fit ("sales or customer service")** | **Yes** | Sales: right-sized credit and festival stock-up offers (Paytm's loan distribution). Service: proactive cash-flow help, udhaar collection, device fixes. |
| 5 | **Compliance: lending** | **Yes** | AI never sanctions or auto-takes a loan. The lender decides. Show the **KFS** before acceptance; mention the **cooling-off period (≥1 day)** *(RBI Digital Lending Directions 2025)*. The lender is named in every offer. Repayment plans/restructuring are human/lender approval only. |
| 6 | **Compliance: data / consent** | **Yes** | **DPDP Act 2023** consent: purpose-specific, revocable, logged in a **consent ledger**. AA consent artefact (purpose, data types, duration). Data minimisation: only aggregates are sent to the LLM. |
| 7 | **Compliance: contacting people** | **Yes** | Udhaar reminders are sent **in the merchant's name, on the merchant's approval**, politely, with opt-out. No messages 7pm–8am (we adopt RBI's recovery-agent calling window from its Aug 2022 circular as a conservative house rule). Max 1 reminder per customer per 3 days. |
| 8 | **Feels like surveillance** | **Yes** | Opt-in, merchant-first, explains every number ("why?" button), and the merchant can delete data. |
| 9 | **Rural / language / low literacy** | **Yes** | Voice-first on the Soundbox (no smartphone needed for briefings); Hindi, Marathi and Hinglish; numbers spoken as merchants say them ("aath hazaar"). |
| 10 | **LLM hallucinating money numbers** | **Yes** | **The LLM never does arithmetic.** All money numbers come from deterministic code / SQL tools. The LLM only chooses tools and phrases. Every outgoing message is checked against tool outputs. |
| 11 | **Voice command fraud** ("someone else talks to the Soundbox") | **Yes** | Voice can *ask* and *propose*; any money movement needs confirmation on the merchant's phone (biometric/app approval). |
| 12 | **Forecast wrong** | **Partly** (inherent) | Probabilistic bands, conservative P20 for decisions, shows confidence, learns from errors. Backtest MAPE is shown on the console. |
| 13 | **OCR of handwriting is unreliable** | **Partly** | PaddleOCR-VL (Devanagari-capable) + LLM structuring, plus a **confirmation screen**, with low-confidence fields highlighted. For the demo, test with your own neatly written khata page. Printed supplier invoices are the reliable path. |
| 14 | **Cost at scale (1.6 cr merchants)** | **Yes** | Event-driven (wakes on new data / daily batch), small open models, forecasting on CPU (Chronos-2 is 120M params). The LLM runs only for conversations and briefings. |
| 15 | **Moral hazard: pushing loans to stressed merchants** | **Yes** | Policy ranks **non-credit actions first** (collect udhaar, re-time supplier). Credit only if projected debt-service ≤ a set share of forecast inflow (e.g. ≤35% of P20 inflow); otherwise it says no and gives reasons. **This "AI says no" moment is in the demo.** |

---

## 7. Data: what your friends keep, change and add

**Short answer: they don't have to start over. Keep about 70%, drop the low-value sources, and add the "money-out" and "off-Paytm" data, because Munimji needs both sides of the cash book.**

### 7.1 KEEP (still essential)
| Source | Why it matters for Munimji |
|---|---|
| Synthetic merchant + daily transactions + loans tables | The core |
| **Paytm public disclosures** (GMV, 1.64 cr devices, repeat-borrower mix, Q4 FY24 loan ticket ~₹2.05 lakh) | Calibration and the pitch narrative |
| **Festival / holiday calendar** (Diwali, Ganesh Chaturthi, Navratri, Eid, Christmas, wedding season, salary days) | The biggest driver of the forecast, and the source of false alarms |
| **Weather: Open-Meteo historical (and IMD)** for Mumbai | The monsoon dip story; weather-aware forecast |
| **NPCI UPI monthly stats** | Macro growth trend; P2M ticket-size calibration |
| **MSME / Udyam geography** | Persona mix by city/state (lighter use now) |

### 7.2 DEPRIORITISE (nice-to-have; skip if short on time)
Google Trends, news scraping, MOSPI macro, GST collections, e-way bills, CIBIL/CRIF industry reports, MSME Samadhaan. These were for Relay's "investigation agent". For a 14-day cash forecast they add little and cost hours.

### 7.3 ADD (new tables Munimji needs)
| New table | What | Why |
|---|---|---|
| `bank_statement_aa` | Bank account transactions in **AA / ReBIT FI JSON format** (DEPOSIT type): all UPI credits incl. other QRs, cash deposits, debits | Solves the multi-QR blind spot; realism (actual AA schema) |
| `cash_ledger` | Daily cash in/out the merchant reports by voice | Solves the cash blind spot |
| `payables` | Supplier bills, rent, salaries, electricity, other EMIs: amount, due date, recurrence, flexibility | The "money-out" side of the forecast |
| `udhaar_ledger` | Customer, phone, amount, date given, expected date, status | Receivables to collect |
| `customers` | Customer names / contacts for payment links | Collection action |
| `suppliers` | Supplier, cycle, typical bill, flexibility | Re-timing action |
| `loan_products` | Lender partner products: amount bands, tenor, rate/APR, fees, KFS text | Credit offers + RAG |
| `consents` | Consent artefacts (purpose, scope, expiry) | DPDP/AA compliance demo |
| `device_events` | Soundbox online/offline, announcements | Device-health case |
| `actions` / `outcomes` | Every agent action, approval, result; treatment/control flag | Verify / learn / uplift |
| `documents` | Khata and bill images and their extracted JSON | Vision demo |

### 7.4 Message to send your friends
> "Keep generating merchants, daily transactions, loans, the festival calendar and Mumbai weather. Skip Trends/news/macro for now. Add: (1) bank statements in AA format that include PhonePe/GPay/cash-deposit credits, (2) daily cash in/out, (3) payables (supplier, rent, salary, EMIs) with due dates, (4) udhaar ledger with customers, (5) lender loan products with KFS fields. Split each merchant's sales across Paytm QR / other UPI / cash / card using the persona mix in §8. Write 4–6 photos of handwritten khata pages and 3 printed supplier bills for the vision demo."

---

## 8. Making mock data realistic: the simulation design

**Principle:** don't generate random numbers. Generate **behaviour**: customers arriving, paying in different ways, festivals, rain and salary days. Then derive the transactions from that. Calibrate to public numbers, and write down every assumption.

### 8.1 Time window
- **1 June 2025 → 28 Nov 2026** (~18 months), so there is a *previous* Diwali (20–21 Oct 2025) to learn the seasonal pattern before Diwali 2026 (8 Nov 2026).
- The demo's "today" = **Sat 28 / Sun 29 Nov 2026**: post-Diwali dip, wedding season, rent due 1 Dec, salary-week sales early December.
- Verify all 2026 festival dates against a published holiday list before building.

### 8.2 Personas (Mumbai demo cast)
| ID | Persona | Area | Language | Pay-mode mix (Paytm QR / other UPI / cash / card) | Demo role |
|---|---|---|---|---|---|
| M1 | **Sunita's Kirana** | Kurla | Hindi | 35 / 30 / 30 / 5 | **Hero**: shortfall → plan → udhaar collected |
| M2 | **Ganesh Vada Pav** | Dadar | Marathi | 30 / 25 / 45 / 0 | Cash-heavy; rain dip; voice cash log |
| M3 | **Imran Mobile Accessories** | Andheri | Hinglish | 50→20 / 20→50 / 25 / 5 | **Diversion**: Paytm share drops, bank total steady |
| M4 | **Lakshmi Tailors** | Ghatkopar | Hindi | 40 / 30 / 30 / 0 | **False alarm**: seasonal (wedding/festival cycle) → no action |
| M5 | **Rajesh Hardware** | Thane | Hindi | 45 / 25 / 20 / 10 | **Genuine stress** → Relay evidence pack → lender human decision |
| M6 | **Fatima Bakery** | Bandra | Hindi/English | 40 / 30 / 25 / 5 | Soundbox silent → device ticket, not risk |
| + | 5,000–10,000 background merchants | MMR mix | | sampled | Portfolio stats, control group |

Background portfolio category mix (assumption, tune it): kirana 35%, food/QSR 20%, apparel/tailor 10%, pharmacy 8%, mobile/electronics 7%, hardware 5%, salon 5%, bakery/sweets 5%, other 5%.

### 8.3 Generative model (per merchant, per day)
```
footfall_d   ~ Poisson( base_λ × weekday_mult × month_mult × festival_mult
                        × salary_week_mult × weather_mult × trend × shock )
ticket_i     ~ LogNormal(μ_category, σ_category)         # per transaction
pay_mode_i   ~ Categorical(persona_mix_d)                 # Paytm/other UPI/cash/card
udhaar_i     ~ Bernoulli(p_udhaar_category)               # some sales on credit
```
- **Paytm transactions** = footfall × share on Paytm QR → `daily_transactions` (what Paytm sees).
- **Bank statement (AA)** = Paytm settlements (T+0/T+1) + other-UPI credits (instant) + card settlements + occasional cash deposits − debits (supplier UPI payouts, rent, EMIs, **daily loan EDI**).
- **Cash ledger** = cash sales − cash expenses (milk, labour, small purchases).
- **Udhaar**: amount given on credit; repayment lag ~ Gamma (mean 12–20 days); 5–10% never repaid (assumption).
- **Payables**: supplier cycles (weekly or fortnightly for a kirana, daily for food stalls), rent on the 1st, salaries on the 1st–7th, electricity monthly.
- **Loan**: principal ~₹1–3 lakh (Paytm Q4 FY24 average ticket ₹2.05 lakh); daily EDI = principal × (1 + annual rate × tenor_years) / repayment_days (simplified flat; label it an assumption). Auto-deducted from Paytm settlements; if settlements < EDI → partial/missed.

### 8.4 Multipliers and calibration sources
| Factor | Value (starting point) | Source / basis |
|---|---|---|
| UPI P2M average ticket | ~₹590 overall; kirana μ such that mean ≈ ₹250–400; electronics higher | Worldline: merchant ATS ₹592 (2025) |
| Small-ticket share | ~86% of P2M txns < ₹500 | IIMB CDPG |
| Weekday | Sun ×1.15, Mon ×0.9 (category-specific) | Assumption; tune |
| Salary week (1st–7th) | ×1.10–1.20 | Assumption |
| Festival | Diwali week ×1.6–2.5 for sweets/apparel/electronics, ×1.3 kirana; post-festival 2 weeks ×0.75–0.85 | Assumption; shape from the user's jewellery example |
| Ganesh Chaturthi (Mumbai) | ×1.3–1.8 sweets/flowers/decor | Assumption |
| Weather | Daily rain > 50 mm: street food ×0.55, kirana ×0.85; > 100 mm: ×0.35 / ×0.7 | **Real rainfall** from Open-Meteo archive for Mumbai (lat 19.07, lon 72.88); multiplier is an assumption |
| Pay-mode mix | Persona table; rural personas cash 40–50% | PayNearby: UPI+Aadhaar = 61% at semi-urban/rural stores |
| Paytm share of UPI | Merchant-level 30–60% of digital | Paytm ~8% national UPI share (Oct 2026); merchants with a Paytm Soundbox skew higher |
| Repeat borrowers | >50% of loans | Paytm Q2 FY27 |
| Delinquency base | ~2% portfolio 90+ DPD; stress cohort 10–15% | CIBIL–NSIC micro 2.2% |
| Udhaar share of kirana sales | 8–15% (assumption; no 2026 survey found) | Flag as assumption |

### 8.5 Injected scenarios (ground truth labels)
Each merchant gets a hidden `scenario` label so you can measure Relay's accuracy:
`healthy`, `seasonal_dip`, `rain_shock`, `device_offline`, `qr_diversion`, `temporary_disruption` (renovation/illness), `genuine_decline`, `growth`.

### 8.6 Validation checks (show these on one slide: "our mock data is calibrated")
- Distribution of ticket sizes: mean ≈ target, % under ₹500 ≈ 86%.
- Weekly and annual seasonality visible; Diwali 2025 and 2026 spikes; monsoon troughs that line up with **real** Mumbai rain days.
- Paytm share vs bank total per persona.
- Portfolio 90+ DPD ≈ 2%.
- Backtest: train to 31 Oct 2026, forecast 1–14 Nov, report MAPE.

### 8.7 Realism extras
- Bank statements in **ReBIT AA FI schema** JSON (DEPOSIT: `Profile`, `Summary`, `Transactions` with `txnId`, `type` CREDIT/DEBIT, `mode` UPI/CASH/OTHERS, `amount`, `currentBalance`, `transactionTimestamp`, `narration` like `UPI/CR/4123.../PHONEPE/...`).
- Realistic UPI narrations, Indian names, Mumbai pin codes, MCC codes (5411 grocery, 5812 restaurants, 5732 electronics, 5651 apparel, 5251 hardware, 5462 bakery).
- Handwritten khata pages: actually write them (Devanagari + numerals), photograph them in shop-like lighting.
- Supplier bills: print 3 realistic GST-style invoices (fictional distributor names).

### 8.8 Generator implementation
Python 3.11, `numpy`, `pandas`, `pydantic` (schemas), seed-controlled (`--seed 42`) so the demo is reproducible. Output: Postgres tables plus JSON for AA statements. Script: `data/generate.py --merchants 10000 --start 2025-06-01 --end 2026-11-28`. Fetch Open-Meteo once and cache it as CSV (no live dependency on demo day).

---

## 9. System architecture

```
                         ┌───────────────────────────── EXPERIENCE LAYER ─────────────────────────────┐
                         │                                                                             │
  Merchant phone         │  Munimji App (Expo / React Native)   Soundbox Simulator (Next.js /soundbox) │
  (camera, mic)  ───────▶│  • onboarding+consent • khata scan   • big ₹ display • speaks (Edge TTS)    │
                         │  • forecast • plan approvals • chat  • push-to-talk "Munimji" button        │
  Customer phone ───────▶│  Pay Page (Next.js /pay/[id])  — mock UPI intent, pays udhaar              │
  Judges/Lender  ───────▶│  Relay Console (Next.js /relay) — portfolio, cases, evidence, approvals,    │
                         │                                   agent trace, uplift                       │
                         └──────────────▲───────────────────────────────▲──────────────────────────────┘
                                        │ REST + WebSocket (events, audio)
                         ┌──────────────┴───────────────────────────────┴──────────────────────────────┐
                         │                       MUNIMJI CORE (FastAPI, Python)                         │
                         │  ┌──────────────┐  ┌───────────────┐  ┌──────────────┐  ┌───────────────┐   │
                         │  │ Voice Gateway│  │ Agent Orchestr.│  │ Vision Svc   │  │ Event Bus      │   │
                         │  │ VAD→STT→LLM  │  │ (LangGraph)    │  │ OCR→LLM →JSON│  │ (in-proc/Redis)│   │
                         │  │ →TTS stream  │  │ Munim + Relay  │  └──────────────┘  └───────────────┘   │
                         │  └──────────────┘  └──────┬────────┘                                         │
                         │      ┌────────────────────┼─────────────────────────┐                        │
                         │      ▼                    ▼                         ▼                        │
                         │ ┌──────────┐   ┌────────────────────┐   ┌──────────────────────┐             │
                         │ │ Forecast │   │ POLICY / GUARDRAIL │   │ RAG (terms, RBI rules,│             │
                         │ │ Engine   │   │ ENGINE (determin.) │   │ help) — pgvector+bge-m3│            │
                         │ │ Chronos-2│   │ consent, limits,   │   └──────────────────────┘             │
                         │ │ +cov+MC  │   │ hours, approvals   │                                        │
                         │ └──────────┘   └────────────────────┘                                        │
                         └──────────────────────────────┬───────────────────────────────────────────────┘
                                                        │ MCP (tools)
                         ┌──────────────────────────────┴───────────────────────────────────────────────┐
                         │   MOCK "PAYTM + ECOSYSTEM" MCP SERVER (official SDK, spec 2026-07-28, HTTP)  │
                         │ payments • settlements • AA bank statement • loans/EDI • lender offers/KFS •  │
                         │ payment links • supplier payouts • soundbox announce • whatsapp(mock) •      │
                         │ device health • partner risk score • lender case/approval                    │
                         └──────────────────────────────┬───────────────────────────────────────────────┘
                                                        ▼
                         ┌──────────────────────────────────────────────────────────────────────────────┐
                         │ DATA: Postgres (+pgvector) — merchants, txns, aa_statements, cash, payables,  │
                         │ udhaar, loans, products, consents, actions, outcomes, documents, audit_log    │
                         │ Synthetic generator (Python) + cached Open-Meteo + festival calendar          │
                         └──────────────────────────────────────────────────────────────────────────────┘
```

**Why MCP:** in production each tool maps to a real Paytm or partner API (settlements, AA FIU, lender APIs). Swapping mocks for real systems needs no agent changes. Paytm already ships MCP-based products (Agentic AI Card Checkout built on MCP; Paytm PG's ChatGPT integration), so this matches their direction.

### 9.1 Agent graph (LangGraph)
```
           ┌──────────┐   new data / daily 7am / voice query
           │  TRIGGER │──────────────────────────────┐
           └────┬─────┘                              │
                ▼                                    ▼
        ┌───────────────┐                    ┌──────────────┐
        │ 1 MONEY MAP   │ tools: payments,   │ CONVERSATION │ (voice/chat Q&A,
        │ coverage score│ aa_statement, cash │ AGENT        │  calls same tools)
        └──────┬────────┘                    └──────────────┘
               ▼
        ┌───────────────┐ Chronos-2 (festival/salary/rain covariates) quantiles + payables
        │ 2 FORECAST    │ + EDI → Monte Carlo → P(shortfall), date, size
        └──────┬────────┘
               ▼
        ┌───────────────┐ RELAY DIAGNOSIS: seasonal? rain? device? diversion?
        │ 3 DIAGNOSE    │ temporary? genuine? (rules + LightGBM + SHAP + LLM summary)
        └──────┬────────┘
               ▼
        ┌───────────────┐ candidate actions ranked by ₹ gap closed, cost,
        │ 4 PLAN        │ merchant friction; non-credit first
        └──────┬────────┘
               ▼
        ┌───────────────┐ deterministic rules: consent, hours, limits, DTI,
        │ 5 POLICY GATE │ coverage ≥ threshold for credit, human-approval flags
        └──────┬────────┘
               ▼
        ┌───────────────┐ LangGraph interrupt → Soundbox/app asks "haan/na"
        │ 6 APPROVE     │ (lender approval for repayment plans)
        └──────┬────────┘
               ▼
        ┌───────────────┐ MCP tools: payment links, supplier reschedule,
        │ 7 EXECUTE     │ credit application, device ticket, lender case
        └──────┬────────┘
               ▼
        ┌───────────────┐ watch outcomes; compare to control; update
        │ 8 VERIFY/LEARN│ action-success priors per persona
        └───────────────┘
```

---

## 10. AI components in detail

### 10.1 Cash-flow forecasting (the core "brain")
- **Inflows (stochastic):** **Chronos-2** (Amazon, 120M params, Apache-2.0 per the Hugging Face card; runs on CPU or the 4 GB RTX 3050) zero-shot on daily **total** inflow (from the AA bank statement + cash).
  - **Why Chronos-2 over Chronos-Bolt:** Chronos-2 natively accepts **covariates**: past ones (Paytm share, device uptime) and **known-future** ones (festival flags, salary week, weekday, forecast rain). Our forecast is driven by exactly those calendar effects. Its paper reports the biggest gains on covariate tasks (fev-bench), and it leads TimesFM-2.5, TiRex and Moirai-2.0 on GIFT-Eval (win rate 79.8). Independent 2026 evaluations are more mixed: TimesFM-3 leads some subsets.
  - **Why not TimesFM-3:** its weights are non-commercial only.
  - Chronos-Bolt stays as a lightweight fallback.
  - **Licence check:** one derivative page mentions a separate "Amazon Chronos-2 License"; confirm on the official `amazon/chronos-2` card before claiming Apache.
- **Baseline:** `statsforecast` AutoETS / seasonal naive (Nixtla, Apache-2.0). Show both in the backtest: "Chronos-2 with covariates beats the seasonal baseline by X% MAPE" is a credibility point.
- **Outflows (deterministic + some noise):** payables calendar + daily EDI + typical cash expenses.
- **Shortfall:** Monte Carlo, 1,000 paths sampling inflow quantiles → daily closing balance → `P(balance < 0 or < safety buffer)` per day; report the **first day with P ≥ 60%**, the expected gap (P50) and the worst case (P90).
- **Explainability:** decompose the gap into named drivers: "Rent ₹15,000 (1 Dec) + supplier ₹22,000 (3 Dec) + post-Diwali dip −₹6,000 vs normal". This is computed, not LLM-invented.

### 10.2 Relay diagnosis (from v1, upgraded)
Features per merchant (rolling 7/28/90 days): Paytm GMV change, **bank-total change**, **Paytm share of bank credits**, txn count, ticket size, device uptime, EDI success rate, festival/weather flags, same-period-last-year ratio.
**Model choice:**
1. **Rules first.** Transparent, and they handle the clear-cut cases. Judges and lenders can read them.
2. Then **LightGBM** (MIT; CPU, milliseconds) trained on the synthetic `scenario` labels for the ambiguous cases.
3. Plus **SHAP** values, so every diagnosis shows its top 3 reasons ("Paytm share −28%, bank total −2%, other-UPI +31% → diversion").

Considered and rejected:
- **TabPFN-2.5:** the newest tabular foundation model, and it beats tuned XGBoost on small data with no tuning. But its weights are **non-commercial**, so it's at most an offline benchmark slide ("LightGBM is within X% of TabPFN"), not the shipped model.
- **A single decision tree:** maximally readable, but weaker. Use a depth-3 tree only as the "explain the rules" visual if you want one.

Diagnosis table:
| Signal pattern | Diagnosis | Action |
|---|---|---|
| Paytm ↓, bank total ≈ same, other-UPI ↑ | **QR diversion** | Gentle nudge + value reminder (no risk flag) |
| Paytm ↓ to ~0, bank credits continue, device offline | **Device issue** | Device ticket / FSE visit |
| All ↓, matches last year's post-festival shape | **Seasonal** | **No action** |
| All ↓ on heavy-rain days | **Weather shock** | No action; widen forecast band |
| All ↓ sharply, merchant says "renovation" | **Temporary disruption** | Merchant plan; lender informed if EDI affected |
| All ↓, EDI failing, no seasonal explanation, unresponsive | **Genuine decline** | Evidence pack → lender human decision |
| Sustained ↑, EDI perfect | **Growth** | Top-up / stock-up offer |
The LLM writes the **case summary** from these computed facts only.

### 10.3 Agents and LLM
- **Orchestrator:** LangGraph (MIT): graph state, interrupts for human approval, checkpointing.
- **LLM: open-weight models served by Groq** (your API key; no local LLM, since the RTX 3050's 4 GB can't host a useful agent model).
  - **Agent / tool calling / planning:** `openai/gpt-oss-120b` on Groq (Apache-2.0 open weights, tool use, production tier).
  - **Translation + phrasing:** the same model, or a smaller production text model if your Groq console lists one. Fewer models means fewer failure points.
  - **Vision fallback:** Groq's multimodal Qwen preview model (listed as `qwen/qwen3.6-27b`, preview), only if local OCR fails.
  - **Check `console.groq.com/docs/models` tonight.** The catalogue changed in 2026 (Llama models were shut down), so pin exact model IDs in `.env`.
  - Paytm itself runs AI workloads on Groq (AIM), a nice alignment line.
  - **Rate limits:** free/dev tiers have per-minute token caps. Cache the briefing and plan text, and pre-compute the plan when the forecast updates.
- **Future scope (not now):** Sarvam-30B/105B (Apache-2.0, Indic-strong) self-hosted; Ollama local models for offline shops.
- **Prompting rules:** system prompt in Hinglish persona "Munimji": respectful ("aap"), short sentences, rupees as spoken ("aath hazaar"), never states a number not returned by a tool, always offers a "kyun?" (why) explanation.
- **Structured outputs:** pydantic schemas for every extraction (cash log, khata entries, plan).

### 10.4 Voice (the "wow"): Whisper + English pivot + Edge TTS
**Multilingual strategy (your design): an English pivot.**
```
merchant speaks (Hindi / Marathi / Hinglish / any)
   → Whisper STT (auto language-ID) → original transcript + lang code
   → LLM call 1 "TRANSLATE_IN": → {english, lang, script, entities:{amounts, names, dates}}
       (rule: never alter numbers or names; keep amounts as digits)
   → LangGraph agent works ONLY in English (tools, policy, plan)
   → LLM call 2 "TRANSLATE_OUT": English reply → merchant's language, in native script
       (Devanagari for hi/mr so Edge TTS pronounces it naturally; rupees spoken as "आठ हज़ार")
   → Edge TTS voice for that lang → stream audio to app / Soundbox
```
- **Why this is good:**
  - One agent prompt and one set of tools in English, so it's easy to debug and evaluate.
  - Any language Whisper and the LLM know works on day one.
  - Store both the original and the English text in the audit log, which is good for compliance.
- **Latency tip:** if the round trip feels slow, merge TRANSLATE_OUT into the agent's final step ("reason in English, answer in {lang}"). Keep TRANSLATE_IN separate so the agent always sees clean English.
- **Number safety:** after TRANSLATE_OUT, check that every ₹ amount in the output exists in the English source (policy rule R8). If not, regenerate.

**STT: Whisper**
- **Primary:** `whisper-large-v3-turbo` (or `whisper-large-v3`) **on Groq**. Very fast and needs no VRAM. Check which Whisper IDs your console lists.
- **Local fallback (fits the RTX 3050):** `faster-whisper` with **large-v3-turbo int8**. Reported peak ≈ 1.5 GB VRAM, so it fits in 4 GB alongside nothing else heavy.
- **Honesty on accuracy:** zero-shot Whisper is weak on Hindi (large-v3 ≈ 50 WER on FLEURS Hindi in one report; fine-tunes reach ≈ 29). Mitigate with:
  - push-to-talk in a quiet moment;
  - a `prompt` / `initial_prompt` with domain words ("udhaar, supplier, Paytm, hazaar, Ramesh ji");
  - a **read-back confirmation** before any action;
  - rehearsing the exact demo phrases;
  - Hinglish fine-tunes (e.g. Oriserve Whisper-Hindi2Hinglish) as an optional local swap.
- Whisper also has a built-in `translate` task (audio → English). It's useful as a cross-check, but keep the LLM pivot so you get the entities JSON.

**TTS: Edge TTS**
- `edge-tts` voices: `hi-IN-SwaraNeural` / `hi-IN-MadhurNeural`, `mr-IN-AarohiNeural` / `mr-IN-ManoharNeural`. Bengali, Gujarati, Tamil, Telugu, Kannada and Malayalam voices exist too; list them with `edge-tts --list-voices`.
- Honest note: it's an open-source client for Microsoft's online voices and needs internet. **Pre-generate and cache** all scripted lines as MP3s.

**Plumbing:** keep it simple. A FastAPI WebSocket receives a push-to-talk audio blob (webm/ogg) → STT → pivot → agent → TTS → returns MP3/stream. Use Silero VAD only if you add hands-free mode. Skip Pipecat for the hackathon; it adds setup time without demo value.

**Future scope:** AI4Bharat IndicConformer / Indic Parler-TTS, Sarvam speech models, for fully self-hosted Indic voice.

- **Latency target:** < 3 s from end of speech to first audio (Groq STT + 2 short LLM calls + Edge TTS).
- **Soundbox payment announcement:** *"Paytm par ₹500 prapt hue — Ramesh ji ka udhaar"*, then Munimji adds *"Guruvaar ka gap ab ₹7,500 hai."*

### 10.5 Vision (khata and bill scanning): document-parsing models, two steps
**Design: "OCR model reads → LLM understands".**
1. A small, fast document-parsing model turns the photo into text/Markdown with layout.
2. Groq `gpt-oss-120b` maps that text to the JSON schema (`{entries:[{name, amount, date, type: udhaar_given|udhaar_paid}], confidence}` for khata; `{supplier, invoice_no, amount, due_date, gstin}` for bills).
3. Deterministic validation: amounts are numbers and totals add up.
4. **Confirmation screen** with low-confidence fields highlighted.

This beats one big VLM on a 4 GB GPU and keeps each piece swappable.

**OCR model shortlist (2026), and what fits your RTX 3050 (4 GB):**
| Model | Size / runs on | Licence | Strength | Devanagari (Hindi/Marathi)? | Verdict |
|---|---|---|---|---|---|
| **PaddleOCR-VL-1.6** (Baidu) | 0.9B, ~1.9 GB, fits the 3050 | Apache-2.0 | 96.34 on OmniDocBench; 109 languages; handles handwriting | **Yes, explicitly** (Hindi, Marathi, Bhojpuri… listed) | **Primary.** The only top model that clearly covers your scripts |
| **OXR-1.0** (SoMark, Oct 2026) | 1.3B; ~2.6 GB in bf16, should fit (test it) | "OXR Open Source License" (Apache-2.0 based, extra terms) | #1 on olmOCR-Bench (87.84), OmniDocBench (97.18), DocParsingBench (its own benchmark); fastest in SoMark's test | **Not documented.** Likely CJK/English-centric | **Benchmark candidate.** Use it if it reads your khata photos better |
| **OCRia-nano-1** (LlamaIndex, 23 Nov 2026) | 8.1M params total, **CPU**, ~0.4 s/page; pairs with LiteParse | Modified OpenRAIL | Very fast, beats Tesseract per LlamaIndex; good for printed docs/tables | **Not documented.** Likely Latin-script | **Printed bills (CPU path)** if it reads ₹ amounts reliably; too new for handwriting |
| OCRia-1 (4B) | Too big for 4 GB at full precision | open weights | Complex docs | unknown | Skip |
| Chandra OCR 2, DeepSeek-OCR 2, olmOCR 2 | 6.8–12 GB VRAM | mixed (Chandra revenue-capped) | | olmOCR weak on Devanagari | Don't fit / skip |

**Tonight's 30-minute bake-off (do it before committing):**
1. Run 6 khata photos (your handwriting, Devanagari + digits) and 3 printed bills through PaddleOCR-VL-1.6, OXR-1.0 and OCRia-nano-1.
2. Score character accuracy on names and amounts.
3. Pick a winner per document type.
4. Expected outcome: PaddleOCR-VL for khata; OCRia-nano-1 or PaddleOCR-VL for bills.

**Fallback:** send the image straight to a Groq multimodal model (Qwen preview) if local OCR fails on stage.

**Capture UX (replaces OpenCV):** use the phone's native document scanner from the Expo app (an ML Kit / VisionKit document-scanner plugin). It does edge detection, crop and perspective correction on-device, with the familiar "scanning" animation. Less code than OpenCV and looks more polished. PaddleOCR-VL's pipeline also handles orientation and layout itself.

- **Stretch:** count currency notes from a photo of the cash drawer. Gimmicky; skip.

### 10.6 RAG (where it is actually useful)
- **Corpus (write your own summaries; don't paste copyrighted text):**
  1. Mock lender product sheets + KFS fields (rates, fees, tenor, prepayment, cooling-off).
  2. A plain-language summary of RBI Digital Lending rules (KFS, cooling-off, DLG 5%, LSP disclosure) and recovery conduct.
  3. Munimji help / FAQ (how links work, consent, deleting data).
  4. Paytm product facts (Soundbox, settlements, EDI).
- **Stack:** pgvector (or Chroma) + **bge-m3** embeddings (multilingual, MIT), hybrid BM25 + vector, top-k 4, cite the chunk.
- **Used for:** "Is loan pe kitna byaaj lagega?", "Agar main loan cancel karun?", and the **policy engine's** explanation text.
- **Not used for:** merchant numbers. Those always come from SQL/MCP tools (precise, no hallucination).

### 10.7 MCP tool server (mock Paytm): a legitimate MCP server
**Make it real, not "MCP-flavoured":**
- Build with the **official MCP Python SDK** (`mcp` package; its `FastMCP` server class). Target the **latest spec, 2026-07-28**: it's stateless (no session handshake; version and capabilities travel in each request's `_meta`), so any request can hit any server instance.
- **Transport: Streamable HTTP** (the old HTTP+SSE transport is deprecated). Also expose stdio for local tools.
- Declare proper **tool schemas** (typed params via Pydantic), **tool annotations** (`readOnlyHint` for `get_*`, `destructiveHint` for money-moving tools), and **resources** (e.g. `munimji://merchant/{id}/moneymap`) plus a couple of **prompts** (e.g. `morning_briefing`).
- Auth: a simple bearer token for the hackathon; in production, OAuth per the spec (the new spec adds issuer validation).
- **Prove it's legitimate on stage:**
  - open the same server in the official **MCP Inspector**, and/or connect it to any MCP client (e.g. Claude Desktop) and call `get_udhaar`;
  - pitch line: *"The same MCP server works with any agent, ours or Paytm's own."*
- LangGraph consumes it via **`langchain-mcp-adapters`** (`MultiServerMCPClient`), which turns MCP tools into LangGraph tools. Check that the adapter version supports the 2026-07-28 spec; pin versions tonight.
- Money-moving tools require an `approval_token` argument issued only by the app's confirm step (policy R1). The server rejects calls without it, so the guardrail is enforced *in the tool layer*, not just in prompts.

Tools (each logs to `audit_log` and emits a trace event):
```
get_merchant_profile(merchant_id)
get_paytm_transactions(merchant_id, from, to)
get_settlements(merchant_id, from, to)
get_aa_bank_statement(merchant_id, consent_id, from, to)
get_cash_ledger(merchant_id, from, to) / log_cash(merchant_id, entries)
get_payables(merchant_id) / add_payable(...) / reschedule_payable(payable_id, new_date, split)
get_udhaar(merchant_id) / add_udhaar(...) / send_payment_link(udhaar_id, channel)
get_loan(merchant_id) / get_edi_schedule(loan_id)
get_credit_offers(merchant_id, amount, tenor)   # returns lender, APR, fees, KFS
create_credit_application(offer_id, approval_token)   # requires merchant approval token
get_device_health(merchant_id) / create_device_ticket(...)
get_partner_risk_score(merchant_id)   # stands in for Paytm ARMS-like score
create_lender_case(merchant_id, evidence_pack) / get_lender_decision(case_id)
soundbox_announce(merchant_id, text, lang)
send_whatsapp_mock(to, template, params)
get_weather(city, date) / get_calendar_events(city, from, to)
```
**Demo moment:** the Relay console's **Agent Trace** panel streams these calls live, e.g. `get_aa_bank_statement → forecast → get_udhaar → send_payment_link ×3`.

### 10.8 Policy / guardrail engine (deterministic, Python)
```
R1  No money movement without merchant approval token (app confirm).
R2  No outbound customer/supplier messages 19:00–08:00; ≤1 reminder / customer / 3 days.
R3  Credit offers only if coverage_score ≥ 0.6 AND projected (EDI + new EMI) ≤ 35% of P20 daily inflow.
R4  Non-credit actions must be offered before credit when they can close ≥50% of the gap.
R5  Restructuring / repayment plans → lender case, human decision only.
R6  Every offer shows lender name, APR, total cost, cooling-off (≥1 day) before acceptance.
R7  Consent must be active and purpose-matching for every data tool call (AA/consent ledger).
R8  LLM output with a ₹ amount must match a tool-returned value (post-check), else regenerate.
R9  No adverse action (blocking, reporting) by AI.
```
**Demo moment (the "AI says no"):** Rajesh asks for ₹1 lakh. Munimji declines: "EMI aapki kamai ka 52% ho jayega. Pehle ₹18,000 udhaar wasool karte hain." The rule fires visibly in the trace.

---

## 11. Tech stack (open source first)

| Layer | Choice | Licence / note |
|---|---|---|
| Layer | Choice | Runs where | Licence / note |
|---|---|---|---|
| Merchant app | **Expo (React Native)**, expo-camera, expo-audio, document-scanner plugin, NativeWind | Phone | MIT |
| Web (Soundbox sim, Pay page, Relay console, Impact) | **Next.js 15 (App Router)**, Tailwind, shadcn/ui, Recharts | Laptop | MIT |
| Realtime | WebSocket (FastAPI) | Laptop | MIT |
| Backend | **FastAPI** (Python 3.11), Pydantic v2, SQLAlchemy | Laptop CPU | MIT/BSD |
| Agent orchestration | **LangGraph** (+ `langchain-mcp-adapters`) | Laptop CPU | MIT |
| Tools protocol | **Official MCP Python SDK** (FastMCP server), spec **2026-07-28**, Streamable HTTP | Laptop CPU | MIT |
| LLM (agent, translate in/out, extraction) | **`openai/gpt-oss-120b` on Groq** (open weights, hosted) | Groq API | Apache-2.0 weights |
| STT | **Whisper large-v3(-turbo) on Groq**; local fallback **faster-whisper large-v3-turbo int8** (~1.5 GB) | Groq / RTX 3050 | MIT |
| Multilingual | **English pivot**: LLM translate-in → agent in English → LLM translate-out | Groq | — |
| TTS | **edge-tts** (hi-IN, mr-IN… voices), MP3 cache | Online | client OSS; voices are Microsoft's |
| Document OCR | **PaddleOCR-VL-1.6** (primary; Devanagari); bake-off vs **OXR-1.0** and **OCRia-nano-1** | RTX 3050 / CPU | Apache-2.0 / OXR licence / OpenRAIL-mod |
| Capture | Native document scanner in Expo (edge detection + crop) | Phone | — |
| Forecasting | **Chronos-2** (covariates) + Chronos-Bolt fallback; **statsforecast** baseline | CPU or RTX 3050 | Apache-2.0 (verify Chronos-2 card) |
| Diagnosis ML | Rules + **LightGBM** + **SHAP** (TabPFN-2.5 only as an offline benchmark) | CPU | MIT |
| Embeddings / RAG | **bge-m3** (~1.1 GB fp16; fits the 3050 or CPU) + **pgvector** | RTX 3050 / CPU | MIT / PostgreSQL |
| DB | **PostgreSQL 16 + pgvector** (Docker) | Laptop | PostgreSQL |
| Observability | Custom trace table → console panel (Langfuse optional) | Laptop | MIT |
| Infra | Docker Compose | Laptop | |

**Hardware profile (RTX 3050, 4 GB VRAM):** at most **one** GPU model loaded at a time. Load PaddleOCR-VL only for scans and unload it after, or run bge-m3 on CPU.
- **Everything heavy that isn't OCR goes to Groq:** LLM, STT.
- **CPU:** forecasting, LightGBM, FastAPI, Postgres.
- **Peak VRAM estimate:** OCR ~2 GB, or local Whisper ~1.5 GB as a fallback, never both.
- **Internet is required** (Groq, Edge TTS). Carry a phone hotspot.

**Future scope (deliberately not now):** AI4Bharat (IndicConformer STT, Indic Parler-TTS), Sarvam-30B/105B and speech models, Ollama local LLMs for offline shops.

---

## 12. Repository layout and API contracts

```
munimji/
  apps/
    merchant/            # Expo RN app
    web/                 # Next.js: /soundbox, /pay/[id], /relay, /impact
  services/
    core/                # FastAPI: REST, WS, voice gateway, vision, policy
      agents/            # LangGraph graphs: munim_graph.py, relay_graph.py
      forecast/          # chronos.py, montecarlo.py, drivers.py
      relay/             # features.py, rules.py, classifier.py
      policy/            # rules.py, checks.py
      rag/               # ingest.py, retrieve.py
      voice/             # pipeline.py (pipecat), tts_cache/
      vision/            # khata.py, bill.py, preprocess.py
    mcp_paytm_mock/      # FastMCP server exposing the tools in §10.7
  data/
    generate.py          # simulation (§8)
    calendars/           # festivals_2025_2026.csv
    weather/             # mumbai_openmeteo_2025_2026.csv (cached)
    docs_rag/            # product sheets, rules summaries (own words)
    demo_assets/         # khata photos, bills
  infra/docker-compose.yml
  DEMO_RUNBOOK.md
```

**Key REST/WS endpoints**
```
POST /onboard/{merchant_id}/consent            → consent artefact (AA mock)
GET  /merchant/{id}/moneymap                   → sources, coverage_score
GET  /merchant/{id}/forecast?days=14           → daily P10/P50/P90, shortfall {date, p, gap}, drivers[]
POST /merchant/{id}/plan                       → ranked actions with ₹ impact + policy results
POST /merchant/{id}/actions/{action_id}/approve → executes via MCP
POST /merchant/{id}/scan (multipart image)     → extracted entries + confidence
POST /merchant/{id}/cash/voice (audio)         → parsed cash entries
WS   /voice/{merchant_id}                      → bidirectional audio stream
POST /pay/{link_id}                            → mock UPI success → events
WS   /events                                   → payment_received, forecast_updated, trace, announcement
GET  /relay/portfolio, /relay/cases, /relay/cases/{id}/evidence
POST /relay/cases/{id}/decision                → lender approve/reject
GET  /impact/uplift                            → treated vs control metrics
```

---

## 13. Demo script (8 minutes: from zero to outcome)

**Setup on stage:**
- Laptop → projector with the Relay console + Soundbox sim.
- A **Bluetooth speaker** as the "Soundbox" (or an old phone running `/soundbox` full-screen beside a speaker).
- Merchant phone with the Expo app.
- A printed **QR card** for judges to open the Pay page.
- A handwritten **khata page**.

| Time | Beat | What the audience sees | Proof point |
|---|---|---|---|
| 0:00–0:45 | **Hook** | Soundbox speaks in Hindi: *"Sunita ji, Guruvaar ko ₹8,000 kam padenge."* Pause. "This message doesn't exist today." | Human moment |
| 0:45–1:30 | **Problem** | 3 numbers: 1.4 cr kiranas, 41% have formal credit, DLG costs rising materially from Q3 FY27 (Paytm's own words) | Real sources |
| 1:30–2:30 | **Onboarding from zero** | App: choose Hindi → link Paytm → AA consent screen (bank) → **coverage meter rises 35% → 78%**: "Paytm sirf 35% dekh raha tha. Ab Munimji 78% dekh raha hai." | Solves the multi-QR blind spot |
| 2:30–3:15 | **Khata scan (vision)** | Phone document scanner snaps the handwritten page → PaddleOCR-VL reads Devanagari → 9 udhaar entries (₹14,200) → confirm | Cool + solves cash blind spot |
| 3:15–3:45 | **Voice cash log** | "Aaj 4,200 cash aaya, 1,500 doodhwale ko diya" → entries appear | Voice, Hinglish |
| 3:45–4:30 | **Forecast** | 14-day chart with band; Thursday red: P=0.78, gap ₹8,000; drivers: rent + supplier + post-Diwali dip | Explainable, quantified |
| 4:30–5:30 | **Plan + act** | 3 options: collect ₹6k udhaar (3 links), split supplier ₹3k to Saturday, ₹10k 7-day credit (KFS). Merchant says *"haan, pehle udhaar"* by voice → links sent | Agentic, non-credit first |
| 5:30–6:15 | **Judge in the loop** | A judge scans the QR → Pay page "Ramesh ji ka udhaar ₹500" → pays → **Soundbox announces** → forecast gap shrinks live → trace panel shows the tool calls | The wow moment |
| 6:15–7:15 | **Relay console** | Portfolio + the 4 cases: seasonal (**no action**), Soundbox silent (**device ticket**), QR diversion (**not distress**), genuine decline (**evidence pack → lender approves repayment plan**). The "AI says no" to an over-leveraged loan | Restraint + escalation + guardrails |
| 7:15–8:00 | **Impact + close** | Uplift vs control (synthetic, labelled). Business model. *"Relay watched the merchant. Munimji works for the merchant."* | Business case |

**Rehearse 5 times. Record a full backup video tonight.**

---

## 14. Build plan (team of 3–4)

**Roles**
- **A, Data + Forecast:** generator, calibration, Chronos-2 with covariates, Monte Carlo, Relay features/rules, uplift.
- **B, Agents + Backend:** FastAPI, LangGraph, MCP mock server, policy engine, RAG, events.
- **C, Voice + Vision:** WS push-to-talk pipeline, Groq Whisper, translate-in/out pivot, Edge TTS cache, OCR bake-off + khata/bill extraction, Soundbox audio.
- **D, Frontend:** Expo app, Next.js Soundbox sim, Pay page, Relay console, Impact page; then the deck and demo rehearsal.

**Tonight (before the event)**
1. Lock scope = MVP F1–F10. Freeze the demo merchant data (seed 42).
2. A: generator with 6 personas + 2,000 background merchants; cache the weather/festival CSVs.
3. B: DB schema + MCP mock tools + `/forecast` and `/plan` endpoints (deterministic first).
4. C: Edge TTS + cached phrases working; Groq Whisper on 10 test Hindi/Marathi utterances (tune the domain-word prompt); **OCR bake-off** (PaddleOCR-VL-1.6 vs OXR-1.0 vs OCRia-nano-1) on 6 khata photos + 3 bills.
4b. B: confirm Groq model IDs (`gpt-oss-120b`, Whisper) and rate limits; MCP server passes MCP Inspector.
5. D: Next.js skeleton pages + Expo skeleton; WebSocket event wiring.
6. Write the khata pages; print bills and the QR card; borrow a Bluetooth speaker.

**Event day (hour by hour; adjust to the official schedule)**
| Block | Goal |
|---|---|
| H0–H2 | End-to-end happy path with no AI: onboarding → forecast → plan → approve → pay → announcement |
| H2–H4 | Plug in the AI: forecast model, LangGraph plan, policy gate, trace panel |
| H4–H6 | Voice (push-to-talk) + khata scan live; Relay console 4 cases |
| H6–H7 | Polish: Hindi copy, animations, uplift chart, "AI says no" |
| H7–H8 | **Feature freeze.** Rehearse ×3, record backup video, finalise deck |

**Golden rule (from past winners):** *build one flow end to end before building ten halfway.*

---

## 15. Pitch deck outline (matches the required structure)
1. **Title**: Paytm Munimji: an AI CFO on every Soundbox. Track 3. Team.
2. **Problem**: Sunita's Thursday; 3 stats; "cash arrives on the wrong day".
3. **Why Paytm, why now**: DLG rising from Q3 FY27; "CFO for every merchant" promise; 1.64 cr Soundboxes; Razorpay has this online only.
4. **Evolution**: Relay → Munimji (the pivot table from §1).
5. **Solution**: See → Forecast → Warn → Act → Verify (Relay loop, merchant-first).
6. **Live demo**.
7. **How it handles the hard parts**: cash/multi-QR (AA + voice + khata), responsible credit, consent, "AI says no".
8. **Architecture + tech stack**: open-source diagram; MCP (2026-07-28 spec); LangGraph; Chronos-2 with covariates; Whisper + English pivot + Edge TTS; PaddleOCR-VL; open-weight gpt-oss on Groq.
9. **USP**: offline-first and voice-first; the whole-money view with consent; non-credit-first; Relay restraint; built on Paytm's existing rails.
10. **Impact & benefits**: merchant / lender / Paytm; synthetic uplift (labelled).
11. **Business model**: §16.
12. **Roadmap**: UPI Reserve Pay supplier autopay, GST invoicing, Paytm Pi SaaS for lenders.
13. **Close**: "Paytm sees the payment. Munimji sees the month."

---

## 16. Business model and impact maths

**How Paytm makes money**
1. **More loan distribution**: right-sized, well-timed offers to merchants who can repay → distribution fees + trail revenue (repeat borrowers are already >50%).
2. **Fewer defaults**: lower DLG losses (Paytm bears up to 5% first loss on DLG loans) and higher **collection bonuses**.
3. **Collections GMV**: udhaar paid through Paytm links = new digital volume on Paytm rails.
4. **Retention / subscription**: the Soundbox becomes indispensable (Paytm calls it "an indispensable operating system"). A Munimji Pro tier (₹49–99/month) is optional; test it, don't promise it.
5. **Paytm Pi**: Relay console as a SaaS for lending partners.

**Illustrative maths (state clearly: assumptions, not Paytm data)**
- Last public quarterly merchant-loan disbursal: ₹1,671 cr (Q4 FY24) → ~₹6,700 cr/yr *floor*. Every **0.5 pp** of defaults prevented ≈ **₹33 cr/yr** of losses avoided for lenders (and, under DLG, partly for Paytm). Today's base is larger.
- If **1 lakh** merchants (0.6% of 1.64 cr devices) collect ₹10,000/month of udhaar via Paytm links → **₹1,200 cr/yr** of new Paytm GMV.
- Lendable base: management says >1 cr of ~1.6 cr device merchants are creditworthy, against ~7 lakh+ loans given cumulatively, so penetration is low. Munimji is a trust-building channel to grow it responsibly.

**Synthetic prototype results (label "simulation, not Paytm data")**
Report from your own run: shortfall-days avoided (treated vs control), on-time EDI rate change, % of gaps closed without credit, false-alarm rate of Relay diagnosis vs ground truth, forecast MAPE vs baseline.

---

## 17. Q&A: tough questions and answers

1. **"Paytm already has ARMS / delinquency prediction. What's new?"** ARMS helps Paytm and lenders. Munimji is merchant-facing: the CFO Paytm's own investor deck promises. It consumes risk scores via a tool rather than replacing them, and adds what Paytm can't see today (other UPI, cash, payables).
2. **"Why not just build Relay?"** We did. Relay is the engine and the lender console. Munimji fixes Relay's two weaknesses: partial visibility and acting *on* the merchant instead of *for* them.
3. **"Merchants won't share bank data."** AA is consent-based and growing (310M+ linked accounts, 500M+ consents). The value exchange is explicit: better forecasts and cheaper, right-sized offers. Even without AA, voice cash logs and khata scans raise coverage, and we show coverage honestly.
4. **"How accurate is the forecast?"** Show the backtest MAPE vs a seasonal baseline. We decide on conservative quantiles (P20), not point estimates, and widen bands when coverage is low.
5. **"Isn't this just pushing loans?"** No. The policy ranks non-credit actions first, credit needs ≥60% data coverage and a debt-service limit, and we demo the AI refusing a loan.
6. **"RBI compliance?"** KFS before any loan, ≥1-day cooling-off, lender named, no auto-loans, human/lender approval for restructuring, DPDP-style consent ledger, AA consent artefacts, quiet hours for messages.
7. **"What if the LLM makes up a number?"** It can't. Numbers come from tools, and a post-check rejects any ₹ amount not returned by a tool.
8. **"Voice in noisy shops? Dialects?"** Push-to-talk, Whisper with a domain-word prompt, an LLM translate-in step that also extracts amounts and names, and a read-back confirmation before any action. Indic-specialised STT (AI4Bharat, Sarvam) is on the roadmap.
9. **"Is handwriting OCR reliable?"** Not perfectly. Hence the confirmation screen, confidence highlighting, and printed bills as the reliable path. It's assistive, not authoritative.
10. **"Cost at 1.6 cr merchants?"** Event-driven. Forecasting is a small CPU model run daily; LLM calls only for conversations and briefings; small open models; cached TTS phrases.
11. **"Why open source?"** Cost at scale, data residency, and Paytm's own stance (the CEO says Paytm builds its own models rather than renting intelligence).
12. **"What about merchants without smartphones?"** The Soundbox speaks briefings and takes push-to-talk; IVR is on the roadmap.
13. **"Razorpay already has a cash-flow forecaster."** For online businesses, with dashboards. We are offline, voice-first, on a device in 1.64 cr shops, and wired to daily loan repayments and udhaar. A different customer.
14. **"How do you know your actions worked?"** Treatment vs holdout control in the simulation; randomised holdouts in production.
15. **"What's the merchant's incentive to keep using it?"** Avoided shortfalls, recovered udhaar (real money), fewer bounced repayments, better offers. The morning briefing makes it a daily habit.
16. **"Udhaar reminders could damage customer relationships."** Merchant-approved, in the merchant's name, polite templates, frequency caps, quiet hours, one-tap opt-out.
17. **"Where's the data from?"** Synthetic, calibrated to public numbers (Paytm disclosures, Worldline/NPCI ticket sizes, PayNearby payment mix, real Mumbai rainfall, the festival calendar). Bank statements follow the ReBIT AA schema. No Paytm private data was used.
18. **"Why Track 3?"** It's an autonomous teammate that decides, takes tool actions, gets human approval where money moves, and reports measured outcomes in sales (credit) and service (cash-flow help).
19. **"What happens with a genuinely failing merchant?"** Relay builds an evidence pack (what changed, why, what we tried, merchant responses) and a human lender decides. No adverse action by AI.
20. **"Scalability / architecture?"** Stateless services, MCP tools mapped 1:1 to existing Paytm/partner APIs, event bus, per-merchant daily batch forecasting.

---

## 18. Numbers to memorise

| Number | What | Source |
|---|---|---|
| **1.64 crore** | Paytm Soundbox/subscription merchants (+27 lakh YoY) | Paytm Q2 FY27 |
| **₹7.1 lakh crore** | Paytm merchant GMV, Q2 FY27 (+26%) | Paytm Q2 FY27 |
| **₹912 crore, +49%** | Financial-services distribution revenue; 34% of revenue | Paytm Q2 FY27 |
| **>50%** | Merchant-loan disbursements from repeat borrowers | Paytm Q2 FY27 |
| **"materially from Q3 FY27"** | DLG costs rising (resumed with largest lender) | Paytm Q2 FY27 |
| **5%** | RBI cap on DLG cover | RBI Digital Lending Directions 2025 / FAQ |
| **₹2,648 cr / ₹225 cr** | Q2 FY27 revenue / PAT | Paytm |
| **~8% / 45% / 32%** | UPI share: Paytm / PhonePe / GPay (Oct 2026) | NPCI via press |
| **1.4 crore** | Kirana stores in India | PIB via KPMG |
| **~91%** | Kiranas' share of grocery | RedSeer |
| **41%** | Registered MSMEs that ever accessed formal credit | MSME Pulse Jul 2026 |
| **₹30 lakh crore** | MSME credit gap (micro ~₹9 lakh cr) | SIDBI |
| **2.2% (+90 bps)** | Micro-business loan delinquency 90+ DPD | CIBIL–NSIC Jun 2026 |
| **61%** | UPI+Aadhaar share of payments at semi-urban/rural stores | PayNearby 2026 |
| **64%** | P2M share of UPI volume | Outlook Business |
| **25.2% → 17.4%** | Top-10 districts' share of UPI volume | Outlook Business |
| **₹592** | Average UPI merchant payment (2025) | Worldline |
| **86%** | P2M transactions under ₹500 | IIMB CDPG |
| **310M+ / 500M+** | AA linked accounts / fulfilled consents | Sahamati Sep 2026 |
| **8.4% / ₹3.82 lakh cr** | AA share of retail+MSME lending value / lending in FY26 | Sahamati |
| **₹2.05 lakh** | Paytm average merchant-loan ticket (Q4 FY24, last public) | Business Standard / Inc42 |
| **≥1 day** | Digital loan cooling-off period | RBI DL Directions 2025 |
| **Mar 2026** | Razorpay Agent Studio launch (incl. Cash-flow Forecaster, online) | Razorpay |
| **6,000 / 100 / 10** | Registrations / offline teams / on stage at the earlier Mumbai edition | Winner's LinkedIn (self-reported) |

---

## 19. Risks and demo-day fallbacks
| Risk | Fallback |
|---|---|
| Venue Wi-Fi fails (Edge TTS, Groq need internet) | Phone hotspot; **pre-cached TTS** for all scripted lines; local faster-whisper int8 on the 3050; pre-computed plans/briefings stored in the DB so the demo runs without fresh LLM calls |
| STT mishears on stage | Push-to-talk + read-back confirmation; a typed fallback box; rehearse the exact phrases |
| OCR misreads khata | Use the pre-tested page; confirmation screen; a "load sample" button |
| Judge's phone can't open the Pay page | Teammate's phone ready; a "simulate payment" button in the console |
| LLM slow | Pre-compute the plan when the forecast updates; LLM only phrases it |
| Something crashes | Seeded DB reset script (`make demo-reset`); **backup video** |
| Overclaiming | Every synthetic number labelled; say "assumption" out loud |

---

## 20. Sources
- Paytm Q2 FY27 Earnings Release: https://paytm.com/document/ir/financial-results/fy2026-27/Paytm-Q2-FY27-Earnings-Release-USD.pdf
- Paytm Q2 FY27 results blog: https://paytm.com/blog/investor-relations/paytm-q2-fy27-results-pat-225-crore-ebitda-rises-90-to-270-crore/
- Paytm Q2 FY27 call transcript (NSE): https://nsearchives.nseindia.com/corporate/PAYTM_30102026193745_SEDisclosureEarningsCallTranscriptFinalQ2FY2027sd.pdf
- "Not renting intelligence" (Adgully): https://www.adgully.com/post/24011/we-are-not-renting-intelligence-vijay-shekhar-sharma-on-paytms-homegrown-ai-bet
- Paytm Intelligence (Pi): https://www.freepressjournal.in/business/paytm-bets-big-on-ai-plans-to-offer-ai-agents-to-banks-and-insurers-in-india-and-uae
- Paytm AI Soundbox: https://paytm.com/blog/artificial-intelligence/paytm-ai-soundbox-transforming-small-business-operations-india/
- Paytm Agentic AI Card Checkout (MCP): https://paytm.com/blog/payment-gateway/paytm-payment-gateway-launches-agentic-ai-card-checkout/
- Paytm AI on Groq (AIM): https://analyticsindiamag.com/ai-news-updates/paytms-ai-workloads-now-powered-by-groq/
- UPI market share Oct 2026: https://lapaasvoice.com/navi-crosses-5-upi-market-share-as-phonepe-google-pay-slip-in-october
- Q4 FY24 merchant loans (Inc42): https://inc42.com/?p=458350
- RBI Digital Lending Directions 2025: https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=12848
- RBI DLG FAQ: https://rbi.org.in/scripts/FAQDisplay.aspx?Id=168
- Digital Lending Directions summary (Legal500): https://www.legal500.com/intelligence/india/technology/digital-lending-directions-2025
- Razorpay Agent Studio: https://razorpay.com/blog/agent-studio-ai-agents-by-razorpay
- BharatPe Credit Coach: https://yourstory.com/2026/09/bharatpe-launches-agentic-ai-credit-coach-gff
- Ask Google Pay: https://www.businesstoday.in/technology/news/story/google-pay-introduces-ai-powered-ask-google-pay-track-spending-understand-sips-and-access-more-credit-546164-2026-07-30
- NPCI agentic payments / Reserve Pay: https://inc42.com/buzz/npci-to-launch-agentic-payments-on-upi-report/
- SIDBI MSME Pulse Jul 2026: https://www.sidbi.in/head/uploads/msmepluse_documents/MSME_Pulse_Digital_Report_July_2026.pdf
- SIDBI annual report (credit gap): https://www.sidbi.in/uploads/announcements/Approved_SIDBI_Annual_Report_F_2026_Part_I.pdf
- CIBIL–NSIC micro credit: https://www.nationpress.com/business/micro-business-credit-swells-to-indian-rupee296-lakh-crore
- KPMG retail Q1FY27 (1.4 cr kiranas): https://assets.kpmg.com/content/dam/kpmgsites/in/pdf/2026/09/the-indian-retail-sector-q1fy27.pdf
- Kiranas' grocery share (RedSeer, via Tribune): https://www.tribuneindia.com/news/business/indias-mass-grocery-continues-to-rely-on-kiranas-report/
- PayNearby 61%: https://cxotoday.com/media-coverage/upi-and-aadhaar-banking-account-for-61-of-transactions-at-semi-urban-and-rural-msme-retail-stores/
- UPI geography / P2M share: https://www.outlookbusiness.com/news/from-cash-to-qr-codes-how-upi-rewired-indias-spending-habits
- Worldline ticket size: https://www.newkerala.com/news/a/india-emerges-as-micro-payments-economy-upi-hits-228-235.htm
- IIMB CDPG (86% < ₹500): https://www.iimb.ac.in/cdpg/pdf/digital-public-infrastructure-truly-scalable.pdf
- Sahamati AA stats: https://sahamati.org.in/
- Sahamati FY26 AA stats: https://investmentguruindia.com/newsdetail/india-s-account-aggregator-ecosystem-facilitates-nearly-3-8-crore-financial-services-in-fy26311603
- Sarvam 30B/105B open weights: https://www.sarvam.ai/blogs/sarvam-30b-105b
- Chronos-Bolt: https://huggingface.co/autogluon/chronos-bolt-small
- Chronos-2 model card: https://huggingface.co/amazon/chronos-2
- Chronos-2 paper: https://arxiv.org/html/2510.15821v1
- Time-series models compared (TimesFM-3 licence): https://pasqualepillitteri.it/en/news/26634/time-series-ai-compared-timesfm-chronos-timestral
- TabPFN-2.5 paper: https://arxiv.org/abs/2511.08667
- OCRia-nano-1: https://www.llamaindex.ai/blog/introducing-ocria-nano-1
- OXR-1.0 (SoMark): https://github.com/SoMarkAI/OXR/
- OXR-1.0 announcement: https://somark.ai/oxr
- PaddleOCR-VL-1.6: https://huggingface.co/PaddlePaddle/PaddleOCR-VL
- OCR roundup 2026 (LlamaIndex): https://www.llamaindex.ai/blog/best-ocr-models
- Groq models: https://console.groq.com/docs/models
- Groq catalogue changes 2026: https://benchlm.ai/blog/posts/groq-is-not-a-model
- MCP spec 2026-07-28: https://blog.modelcontextprotocol.io/posts/2026-07-28/
- faster-whisper: https://github.com/SYSTRAN/faster-whisper
- Whisper and Indic languages (Vividh): https://huggingface.co/blog/adalat-ai/vividh-benchmark
- Future scope: Indic Parler-TTS: https://huggingface.co/ai4bharat/indic-parler-tts-pretrained
- edge-tts: https://github.com/rany2/edge-tts
- Devanagari OCR benchmark (Qwen3-VL): https://arxiv.org/pdf/2606.29213
- Past editions: https://github.com/AmitNIET159/mitra-autonomous-ai , https://github.com/amithrh/saathi-paytm-hackathon
- Mumbai winner's post: https://www.linkedin.com/in/tejas-bavaskar-658238104/
