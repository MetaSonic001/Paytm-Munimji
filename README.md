# Munimji: an AI CFO on the Paytm Soundbox

> **Paytm sees the payment. Munimji sees the month.**
> *"Munimji: aapki dukaan ka hisaab, aapki bhasha mein."*

**Paytm Build for India AI Hackathon · Mumbai · 29 Nov 2026 · Track 3: Autonomous AI Teammates** (also fits Track 1, Merchant Growth AI)

Munimji tells a small shopkeeper, in their own language, that money will run short **before** it happens, then fixes it with their OK:
1. it collects udhaar (customer credit) through Paytm links;
2. it re-times supplier payments;
3. only as a last resort, it offers a right-sized loan from Paytm's lending partners.

It never talks about the merchant's money in front of customers. Paytm and its lenders get a console with explainable merchant-health diagnoses and cases that need a human decision.

**In finance terms:** Munimji is **agentic working capital management (WCM)** for micro-merchants.
- It runs a **probabilistic 14-day cash-flow forecast** to find the **liquidity gap**.
- It closes the gap through **receivables collection** (udhaar), then **payables re-timing** (suppliers), then **cash-flow-based lending** sized to **debt-service capacity**.
- Each action needs **human-in-the-loop** approval.

The terms are explained in the [glossary](#13-glossary).

| Doc | What's in it |
|---|---|
| **This README** | The project, the numbers, what we offer, the architecture, how to run it |
| [MUNIMJI_PLAN.md](MUNIMJI_PLAN.md) | The full product and pitch: 30-second and 2-minute pitch, motivation, comparisons, business case, AI choices, FAQ, sources |
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | What to click and say on stage, the live-day scenarios, fallbacks, tough questions |

---

## 1. The pitch in 30 seconds
> "Rahul runs a kirana in Borivali. Every Paytm Soundbox tells him *₹100 received*. Nothing tells him that next Thursday he'll be **₹11,408 short**, with rent, the dairy and his distributor all due the same week. He finds out when the distributor refuses stock.
>
> Small shops don't fail for lack of profit; they fail when cash arrives on the wrong day. That's a working-capital problem, not a profit problem. **Munimji** is a CFO on the Soundbox. With his consent it sees all of his money, not just Paytm's 35%, and warns him days ahead in Hindi. Then it fixes the gap with his OK: collect udhaar through Paytm links first, move a supplier payment, and only then a small, affordable loan.
>
> Paytm sees the payment. Munimji sees the month."

---

## 2. The problem

**Rahul Sharma runs Rahul General Stores in Borivali West, Mumbai.**
- Every day ₹12–19k comes in through his Paytm QR, a PhonePe QR, card and cash.
- ₹950 goes out automatically as his Paytm loan repayment.
- Three bills land in one week:
  - shop rent of ₹18,000 on 1 Dec;
  - the dairy's ₹8,990 on 2 Dec;
  - the distributor's ₹28,214 on 3 Dec.
- Five regular customers owe him ₹8,500, written in his notebook.

Nobody tells him that **Thursday 3 Dec he'll be ₹11,408 short (86% chance)**. He finds out when the distributor refuses stock or the repayment bounces. Then he borrows from a moneylender at 5–10% a month, or misses an instalment.

Small shops rarely fail for lack of profit. **They fail when cash arrives on the wrong day.** Big companies have a CFO for this; Rahul has a notebook.

### Why Paytm, why now
All sources are in `data/research/facts.csv`.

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
| Top-10 districts' share of UPI volume | **25.2% → 17.4%**: growth is in smaller towns | Outlook Business |
| Account Aggregator | **310M+** linked accounts, 500M+ consents | Sahamati, Sep 2026 |
| Competitor gap | Razorpay's cash-flow agent is for *online* businesses | Razorpay Agent Studio, Mar 2026 |

**Paytm's blind spot:** Paytm has ~8% UPI share and a lot of its merchants' money is cash, so it sees only part of that money. In our demo, Paytm alone sees **35%** of Rahul's money. With consent and voice, Munimji sees **100%**.

### Why we built it
Payments in India are solved; working capital isn't. A shopkeeper can take a UPI payment in a second but can't see next week. Today's tools fall into two groups:
- they look backwards ("you sold ₹9,400 yesterday");
- or they push credit.

We wanted an assistant that looks forward, fixes problems with the merchant's own money first, and speaks his language out loud, on a device that's already on the counter.

*How we got here:* our first idea, *Relay*, was an early-warning tool for Paytm's risk team. It could only see Paytm's slice of a shop's money, and it acted *on* the merchant from the back office. Munimji is the improved version:
- it works *for* the merchant;
- it sees all of their money, with consent;
- it acts before the risk exists.

---

## 3. What we offer

### For the merchant (phone app + Soundbox)
- **Activation and consent:**
  - The merchant picks a language (हिंदी, मराठी or English) and where Munimji may speak.
  - Bank consent goes through Account Aggregator.
  - A coverage meter shows how much of his money Munimji can see: **35% → 70% → 100%**.
  - Before activation, the app shows only what Paytm already shows; everything else is locked, and the server refuses it too.
- **Scan the khata:**
  - Rahul photographs his handwritten Devanagari udhaar page.
  - Two readers extract the entries; struck-off rows count as paid.
  - The total is checked against the balance written on the page, and unsure names turn yellow.
- **Scan supplier bills:** every line (qty × rate), GST and the total are checked, and overcharges are caught. A missing due date is assumed and shown for confirmation.
- **Say the cash:** "Aaj 4200 cash aaya, 1500 doodhwale ko diya." Spoken Hindi and Marathi numbers are understood.
- **14-day forecast:**
  - It shows a risk calendar with the chance of running short each day, and the worst day of the stretch.
  - **Kyun?** breaks the gap into named drivers; these are computed, never written by AI.
- **Plan and approve:**
  - Options are ranked by ₹ impact: udhaar first, supplier timing second, the shortest affordable loan last.
  - A what-if line shows the effect ("if ₹5,100 of udhaar comes in, Thursday drops to ₹6,308").
  - Nothing happens until he says *"Haan, karo."*
- **Udhaar links any day:** polite Paytm links sent in his name, after a confirm. Never at night, and at most one reminder per customer every 3 days.
- **Hisaab:**
  - sales by channel for 7, 30 or 90 days, with a live **Aaj** (today) bar;
  - his best and slowest weekdays, the salary-week lift, and the change from last week.
- **Salah (tips):** every suggestion comes with its reason and one action. A loan warning appears only when the non-loan steps won't cover the bad case.
- **Suniye (listen):** every screen can be read aloud in his language, for merchants who can't or don't want to read.
- **"Suno Munimji":**
  - a hands-free wake word on the Soundbox, and tap-to-talk in the app;
  - common questions are answered in under a second;
  - what-if questions work too: "agar Arif ne paise de diye to?"
- **Soundbox privacy:**
  - During shop hours the Soundbox never says customer names or private money. A udhaar payment sounds like any other payment.
  - Who paid, and the new gap, go privately to the phone.
  - "Speak now" opens a 30-minute window when the shop is empty.
- **Live today card** (*Aaj abhi tak · LIVE*): today's sales and the latest payments, updating as customers pay.

### For his customers
- A **Scan & Pay** QR on the Soundbox standee.
- **Udhaar payment links** that open on any phone in any UPI app.
- Both are sandboxed: no PIN is asked and no money moves.

### Len-Den: everything coming in and going out
The fourth tab is **Len-Den (लेन-देन)**:
- **Lena hai:** udhaar to collect. Scan the khata, or write an entry by hand; names are matched to known customers.
- **Dena hai:** bills to pay. Scan a supplier bill or type one in (supplier, amount, due today / tomorrow / 3 / 7 days). Supplier bills can be split; rent, salary and utilities keep their date.

Both feed the forecast at once. At onboarding the merchant also sets **shop hours**: Munimji talks money on the Soundbox only in the hour before opening and 90 minutes after closing, and calls Rahul only in his day.

### Munimji as a teammate: WhatsApp and phone calls
- **Talks it through, then acts.** In Bolo or on the Soundbox, Munimji offers: *"खाते में 10 लोगों का ₹14,850 उधार बाकी है। सबको व्हाट्सऐप पर पेटीएम लिंक भेज दूँ, या कुछ ही लोगों को?"* Rahul can ask anything first ("Arif kaun hai, kahan rehta hai?", "Meena ka kab se hai?"), say "sirf do ko" (Munimji asks *which two*), name people, or say no.
- **WhatsApp (simulated, `localhost:3000/chats`).** Rahul's WhatsApp Business with real-looking chats (customers, suppliers, family, the kirana group). Each link arrives as a Paytm request card with sent → delivered → read ticks. Paying shows the payment, the customer's "done" and the shop's thank-you. Customer replies are understood: *"Friday tak de dunga"* is recorded as a promise for Fri 4 Dec, and *"maine 600 cash diya tha"* pauses reminders as a dispute. Production: WhatsApp Business Cloud API (one function, `whatsapp.send`).
- **Phone calls (`localhost:3000/calls`), run from the laptop mic and speaker:**
  - **Munimji → Rahul:** a weekly check-in or an urgent alert. It asks if he's free first; if busy, it calls back later. It then states the agenda (built from live data: shortfall, bills, week's sales, udhaar, supplier split, rain, wedding advance, Paytm service, a loan only if needed) and answers any question.
  - **Rahul → Munimji:** a helpline that works from a basic phone.
  - **Munimji → customer:** a follow-up three days after an unpaid WhatsApp link. It negotiates part-now plus a date, records promises, handles disputes and hardship kindly, and escalates refusals to Rahul.
  - **Munimji → supplier:** splits a bill within Rahul's mandate.
  - **Munimji → caterer:** asks a 20–50% advance on a bulk order.
  - **Customer → Munimji:** a call-back, which can also take a message for Rahul ("2 kilo basmati rakh dena").
- **Guardrails on every call:**
  - Policy before dialing: 8 am–7 pm, Rahul's OK, never family he blocked, a WhatsApp link first, max 1 call in 3 days, no call on a dispute or opt-out.
  - The AI and the recording are disclosed in the first sentence, and no amount is said before the person's identity is confirmed.
  - Threats, police/court/CIBIL talk, shaming, OTP/PIN requests, interest and waivers are replaced before they are spoken.
  - Every ₹ is checked against the data (R8).
  - A link is sent only after the person agrees to that amount.
  - Supplier and caterer deals stay inside Rahul's limits; anything outside goes back to him.
- **On Rahul's own phone:** `/calls` → Ring on **📱 Rahul's phone** makes the Munimji app ring full-screen (vibration, Answer/Decline). Rahul talks hands-free through the phone's native mic, and the laptop mirrors the transcript live. On the phone, **Munimji ko call karein** is the helpline (works the same from a basic phone over Twilio).
- **Fully traceable:** each turn records the transcript, the model, tokens, STT/LLM time, actions with results, and guard flags. Twilio-ready: `backend/app/telephony.py` puts the same engine on a real phone line (speech Gather + our TTS), plus inbound and status webhooks.

### For Paytm risk ops and lending partners: the Merchant Health console
- **A sandbox book:** 1,206 merchants and 408 loans, ₹6.5 Cr outstanding.
- **Worklist:** 401 merchants that need a human, ranked by priority and routed to a team. Two-thirds of the book needs no action.
- **Merchant 360:** a view of each merchant, with SHAP reasons and a responsible-lending check ("Munimji says no" to an over-leveraged ₹1 lakh loan).
- **Lender reviews, model quality,** and an **audit log** of every agent tool call.

### For Paytm's engineers
- An **MCP server** with 15 tools, each mapping 1:1 to an existing Paytm or partner API.

---

## 4. Paytm today vs Munimji

| | Paytm today | Munimji adds |
|---|---|---|
| **Soundbox** | Payment announcements. The AI Soundbox (Oct 2025) answers questions about Paytm payments in 11 languages. Newer models show a live transaction count. | Looks **forward** 14 days, plans and acts with approval, and knows when it may speak in front of customers |
| **Money it sees** | Paytm QR, which any UPI app can pay (~35% of Rahul's money) | With AA, voice and scans: other UPI QRs, card, bank, cash, paper khata and supplier bills (70–100%) |
| **Udhaar** | Business Khata: manual entries, reminders, payment links | Reads the handwritten page, ranks who to ask by the cash gap, sends links only after "Haan, karo" |
| **Loans** | Partner loans offered in the app | Loans **last**. It picks the shortest product that fits, refuses unaffordable credit, and gives lenders early warning. |
| **Language** | App mostly English | Whole app in Hindi, Marathi or English; every screen can be read aloud |

**Compared with others:**
- **Razorpay's forecaster** serves *online* businesses on dashboards.
- **Digital khata apps** record the past.
- **Credit assistants** start from the loan.

Munimji starts from the cash gap, often ends with *no* loan, and works by voice on hardware that is already on 1.64 crore counters.

## 5. Why Paytm benefits
1. **Fewer defaults on loans Paytm guarantees.** A warning a week before a repayment bounces is cheaper than collecting after it. Illustrative: every 0.5 pp of defaults prevented on a ~₹6,700 cr/yr merchant-loan floor is about **₹33 cr/yr**.
2. **More and better loans.** Right-sized, well-timed offers go to merchants who can repay; repeat borrowers are already >50% of merchant loans.
3. **Better underwriting data, by consent.** Decisions use 70–100% of a merchant's cash flow, not one QR code.
4. **New volume on Paytm rails.** Udhaar collected through Paytm links is new GMV. Illustrative: 1 lakh merchants × ₹10,000 a month ≈ **₹1,200 cr/yr**.
5. **Retention.** The Soundbox becomes a daily habit, not just a speaker. A Pro tier is worth testing.
6. **It delivers Paytm's own "CFO for every merchant" promise**, on Paytm's rails, with open-weight models.
7. **Easy to adopt.** Replace the mock tools with real API calls; the agents, policy and UI stay the same.

---

## 6. The demo flow
1. **Before activation:** the app shows only Paytm QR sales (₹790 this morning).
2. **Activate:** the merchant picks a language, then where Munimji may talk:
   - app only, or app + Soundbox;
   - Soundbox talk only in "Munimji time" (default: before opening and after closing).

   Then he gives bank consent through Account Aggregator: coverage goes from 35% to 70%, and his money now is ₹16,170.
3. **Scan the distributor bill** (a real handwritten bill):
   - 8 items, ₹28,214; every line and the total are checked.
   - No due date is written, so 5-day credit (3 Dec) is assumed and shown for confirmation.
   - **Shortfall: ₹11,408 on Thursday, 86% chance.**
4. **Scan the khata** (a real handwritten Devanagari page):
   - two readers (OCRia-nano-1 + Qwen vision) find 5 open entries, ₹8,500, matching the balance Rahul wrote;
   - the 2 struck-off rows are read as paid.
5. **Speak cash:** "Aaj 4200 cash aaya, 1500 doodhwale ko diya". Coverage reaches 100%.
6. **Forecast + "Kyun?":** a 14-day band from Chronos-2, with computed drivers.
7. **Plan:**
   - collect udhaar: ₹5,100 expected, gap → ₹6,308;
   - split the distributor payment: ₹14,000 to Saturday;
   - Chhota Credit ₹5,000 for 7 days, only as a bad-case cushion.

   Tick udhaar → **Haan, karo**. LangGraph resumes from the approval interrupt and runs the tools.
8. **A judge pays a link** on their own phone. The Soundbox announces *"पेटीएम पर ₹2,400 प्राप्त हुए"*. Rahul's phone privately shows that Ramesh paid and the gap is down from ₹11,408 to ₹9,008.
9. **Console:**
   - worklist → merchant 360 with SHAP reasons;
   - the responsible-lending check says no;
   - lender review → approve;
   - audit log.

### The live shop day (not a happy path)
Reset puts Rahul at **10:30 am, Sat 28 Nov**; ~₹2,170 has already come in since 8. Reset loads the **demo story** by default:
- Munimji is off;
- Shree Ganesh's ₹28,214 bill and khata page 1 are already recorded;
- Arif hasn't paid a link Rahul sent him 4 days ago.

So one tap on Activate shows Thursday's ₹11,408 gap. Use `?mode=blank` for an empty merchant.

Every event goes through the same path as a real payment: ledger → balance → forecast → Soundbox → phone → console. Trigger events from `localhost:3000/demo`, or have a judge scan the Scan & Pay QR.

| Event | What happens |
|---|---|
| A customer pays the QR (any UPI app) | Soundbox announces the amount; the phone's live card updates; Thursday's gap shrinks by the amount |
| Morning rush | 8 payments in 20 s |
| PhonePe payment / cash sale | Visible only after bank consent / a voice log |
| Fridge repair ₹6,500 | Gap ₹11,408 → ₹17,908; private alert |
| IMD heavy-rain alert | Next two days' sales −32% / −22%; gap grows about ₹8,000 |
| Customer pays a udhaar link | Soundbox says the amount only; the name and new gap go privately to the phone |
| Wedding order ₹72,000 (₹52,000 stock due Friday) | Gap ~₹57,900 → plan adds a **Festival Stock-up Loan ₹50,000 / 45 days** |
| Send udhaar links on a safe week | 5 links go out; a second send the same day is held (3-day rule) |
| Bolo: "udhaar kitna hai?" → "sirf Ramesh aur Arif ko" | Links appear live in those two WhatsApp chats on `/chats`; judge taps one and pays as the customer |
| `/calls` → Munimji calls Rahul | Busy? callback. Free? agenda → questions → "links bhej do" / "Shree Ganesh se baat karo" executed on the call |
| `/calls` → Munimji calls Arif (link unpaid) | Judge plays Arif: "1000 abhi, baaki Friday" → ₹1,000 link on WhatsApp + promise for Fri 4 Dec |

---

## 7. Measured results
All results are on synthetic, calibrated data, labelled as such everywhere.

| What | Result |
|---|---|
| 14-day forecast error, 9 backtests | **Chronos-2 + covariates 18.9% MAPE**, vs 28.0% without covariates and 38.1% seasonal-naive. ~0.4 s per forecast on CPU. |
| Diagnosis accuracy, 300 held-out merchants | **LightGBM 91.7%**, vs 45.3% for a depth-4 decision tree. Shipped as LightGBM + SHAP reasons. |
| Khata extraction, 2 real handwritten pages | **Amounts 13/13, paid (struck-off) rows 13/13, both page balances exact** (₹8,500 and ₹6,350).<br>On page 2, a Devanagari १,३०० misread as 9,300 is fixed by checking the written balance, and flagged.<br>Names: 5/6 on page 2, 2–3/7 on page 1 (hard handwriting); every wrong name is flagged yellow for the merchant. |
| Local GPU OCR alternative (PaddleOCR-VL-1.6, 1B, `tests/paddle_vl_eval.py`, RTX 3050 4 GB) | **Rejected:** it fits (1.9 GB VRAM) but takes 25–174 s per page, read 0/7 amounts on khata page 1, has no struck-off detection, and misread the handwritten bill total. |
| Bill extraction, 3 real photos (`tests/ocr_eval.py`) | **All exact, ~2–4 s per scan:**<br>• handwritten Shree Ganesh bill: 8 lines, ₹28,214;<br>• printed Om Sai GST invoice: ₹8,990, due date read;<br>• handwritten Jai Bhavani bill: **planted 48 × 14 = 762 overcharge caught**. |
| Voice latency | **0.2–0.5 s** from speech to answer text; speech starts ~0.9 s later. Open questions: ~2–7 s. |
| Answer evals (39 cases: Hindi, Marathi, Hinglish, English, what-ifs, 6 attacks) | **39/39 pass:**<br>• intent, numbers and language all 100%;<br>• **no invented ₹: 100%**;<br>• 6/6 attacks blocked;<br>• 97% answered deterministically (p50 11 ms). |
| Live shop day (`tests/live_test.py`) | **16/16 pass:** QR payment, consent visibility, expense, rain, wedding-loan choice, udhaar links, rush |
| Simulated A/B (assumptions shown in the console) | Missed repayments **51.9% → 9.7%**; 33% of gaps closed with no new loan |

### What's real, and what's simulated (be honest on stage)
| Real | Simulated (calibrated) |
|---|---|
| The 5 documents (real photos)<br>Mumbai weather (Open-Meteo)<br>2025–26 festival calendar<br>24 cited facts<br>AA/UPI/RBI rules<br>The models<br>The payment → ledger → forecast loop | 1,206 merchants' daily money<br>Rahul's balances, payables and customers<br>Lender products (fictional names)<br>The A/B simulation<br>Sandbox payments |

- **Calibration targets:**
  - UPI merchant ticket ~₹592, with 86% under ₹500;
  - UPI+Aadhaar share at small stores: 61%;
  - micro delinquency: ~2.2%.
- Assumptions without a public source (for example, udhaar's share of kirana sales) are flagged in `data/calibration/params.csv`.
- Bank statements follow the ReBIT AA schema.
- **The backtest proves the pipeline**, not real-world accuracy. Real accuracy needs a pilot on Paytm data.

---

## 8. Voice: "Suno Munimji", a Jarvis for the shop
- **Wake word:** say *"Suno Munimji"* or *"Hey Munimji"* near the Soundbox (page `/soundbox` → *Enable hands-free*).
  - The browser detects speech, Whisper transcribes it, and anything without the wake word is ignored.
  - "Munimji" alone gets *"जी, बोलिए?"*, and Munimji stays awake for 12 s.
  - The mic pauses while Munimji speaks, so it doesn't hear itself.
- **The app:** tap once and speak. Munimji detects the end of your turn after about 1.2 s of quiet.
- **Deterministic brain first** (`backend/app/services/intent.py`):
  1. **Guard:** prompt injection, OTP/PIN requests and "send money by voice" are refused.
  2. **Wake word.**
  3. **Keyword rules** in Hindi, Marathi, Hinglish and English, in Devanagari or Roman script, including spoken numbers ("chaar hazaar do sau" → 4200).
  4. **Answer templates**, filled only from tool data.
- **Unclear speech:** the LLM only normalises it into English, then the same rules answer. Truly open questions go to the agent, and R8 still strips any number a tool didn't return.
- **Intents covered:**
  - money: shortfall, udhaar (total or per customer), sales, balance, upcoming payments, cash logging;
  - loans: cost, or why one is refused;
  - plans: options, briefing, advice ("koi salah do"), reminders (approval only);
  - what-ifs: "agar Arif ne paise de diye to?", "supplier ko Saturday ko dun to?".

### Rural, low literacy and low network
- **Nothing needs to be read:** one spoken alert, one "Haan, karo", and questions asked aloud. Suniye reads any screen.
- **Their own language** drives the app, the voice and the Soundbox.
  - Hindi, Marathi, Hinglish and English are answered in under 0.5 s.
  - Others (tested: Gujarati, Tamil) take ~3–5 s via a translation step.
- **Bad network:**
  - payment announcements stay on the device;
  - forecasts run overnight on Paytm's servers;
  - the briefing is a few hundred bytes, cached on the device;
  - stale data is never shown as fresh;
  - IVR or SMS serves feature phones.
- **Production Soundbox:** an on-device wake word, so audio leaves the device only after "Munimji".

---

## 9. Architecture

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
 │ OCR: OCRia-nano-1 (CPU) + Qwen vision → reconcile → checks → merchant confirms   │
 │ Insights, tips, Suniye narration: deterministic templates in hi / mr / en        │
 │ Diagnosis: rules + LightGBM + SHAP · RAG: bge-small + pgvector                   │
 │ Policy engine R1–R9 (deterministic) · approval tokens                            │
 └───────────────────────────────────┬──────────────────────────────────────────────┘
          MCP server /mcp/ (official SDK, Streamable HTTP, 15 tools) ◄── any MCP client
                                     │
          Postgres 16 + pgvector (embedded via pgserver, no Docker)
```

**One payment, end to end:**
1. A judge's phone opens `/q` and pays.
2. `POST /api/live/qr-pay` → `live.record()` writes the ledger and updates the balance.
3. The forecast is recomputed.
4. WebSocket events go out:
   - `txn`: the Soundbox speaks and bumps its count, and the phone refreshes;
   - a private `munimji_note` and an `alert` if a gap appears;
   - the console's live panel updates.

**One plan, end to end:**
1. `POST /api/plan`: the planner ranks non-loan options first and picks the shortest allowed loan product.
2. The policy engine checks R3, R4 and R6, and LangGraph pauses at the approval interrupt.
3. The merchant approves, and an approval token is issued (R1).
4. The MCP tools run and every call is logged; then the forecast is checked again.

**Adoption by Paytm:**
- Every MCP tool maps 1:1 to an existing Paytm or partner API: settlements, Account Aggregator FIU, lender offers/KFS, payment links, Soundbox push.
- Swap the mock implementations in `backend/app/tools.py` for real calls; the agents, policy and UI stay the same.
- Any MCP client (Paytm's own agents, MCP Inspector, Claude Desktop) can use the server.

### Guardrails (deterministic, `backend/app/services/policy.py`)
- **R1:** no money movement without the merchant's approval token, enforced *inside* the MCP tools.
- **R2:** no messages 7 pm–8 am; one reminder per customer every 3 days.
- **R3:** credit only if coverage ≥ 60% and repayments ≤ 35% of low-case income.
- **R4:** non-loan steps first.
- **R5:** restructuring goes to a human at the lender.
- **R6:** KFS and a ≥1-day cooling-off before any loan.
- **R7:** bank data only with AA consent.
- **R8:** every ₹ the AI says must come from a tool; unsupported sentences are removed.
- **R9:** no adverse action by AI.
- **Activation lock:** no Munimji feature works before consent.
- **Sandbox payments** never ask for a PIN.

### Tech stack (open source / open weights)
| Layer | Choice |
|---|---|
| Mobile | Expo SDK 58 (React Native), expo-router, react-native-svg, expo-audio, expo-image-picker; UI in hi/mr/en |
| Web | Next.js 16 + Tailwind 4, `qrcode` |
| Backend | FastAPI, psycopg 3, **pgserver** (Postgres 16 + pgvector 0.6, no Docker) |
| Agents | LangGraph 1.x, langchain-mcp-adapters, **MCP Python SDK** (FastMCP, stateless Streamable HTTP) |
| LLM | **openai/gpt-oss-120b** (agent) and **gpt-oss-20b** (translation) on Groq; both open weights |
| Vision | **Qwen 3.8 27B** (open weights) on Groq, as the second khata reader |
| OCR | **OCRia-nano-1** via LiteParse (CPU).<br>**PaddleOCR PP-OCRv5** (Apache-2.0) is switchable via `OCR_ENGINE=paddle`; it is the production path, because OCRia needs a commercial licence at Paytm scale. |
| Speech | **Whisper large-v3-turbo** (Groq), **Edge TTS** |
| Forecast | **Chronos-2** (Amazon, 120M) with festival, salary, weekday and rain covariates; seasonal baseline |
| ML | LightGBM + SHAP |
| RAG | fastembed `BAAI/bge-small-en-v1.5` + pgvector |
| Future | AI4Bharat (IndicConformer, Indic Parler-TTS), Sarvam, NPCI UPI Reserve Pay for supplier payments |

---

## 10. Run it

**Prerequisites:** Python 3.12, Node 20+, Expo Go (SDK 58) on your phone, and the laptop and phone on the same Wi-Fi or hotspot.

```powershell
# one time
cd backend; py -3.12 -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt
$env:PYTHONPATH="."; .\.venv\Scripts\python -m data_gen.generate --merchants 1200 --seed 42
.\.venv\Scripts\python -m data_gen.seed          # load DB, train diagnosis, RAG, backtest (~1.5 min)
cd ..\web; npm install; cd ..\mobile; npm install
```

1. Put your Groq key in `.env` (`GROQ_API_KEY=`). The laptop's address is detected automatically. Without a key, everything except voice and the LLM still works.
2. Start the three parts, each in its own terminal:
   - **Backend:** `cd backend; python app.py` (port 8000; it switches to `.venv` itself and prints the phone URLs).
   - **Website:** `cd web; bun dev` (or `npm run dev`; port 3000).
   - **App:** `cd mobile; npx expo start --lan` (port 8081).

   Or run `./start-all.ps1`, which opens all three.
3. **Windows Firewall:** allow Python and Node on private networks (ports 8000, 3000, 8081). Judges' phones need port 3000 to open the Scan & Pay page.
   **Never run the demo on public Wi-Fi** (venue, café): anyone on that network can open the Expo app (8081), call the API (8000) and trigger scenarios. Put the laptop and your phone on your own phone hotspot, and give its password only to judges who want to scan. Keep the firewall rules on the *Private* profile only, so a network Windows marks as Public stays blocked.
4. **Fresh clone?** The database (`.pgdata/`) is not in git. Run `python -m data_gen.seed` once before starting the API, or onboarding fails with "No sales history … database is not seeded".
5. **Open everything:**
   - Phone: Expo Go → scan the QR in the Expo window.
   - Laptop: `http://localhost:3000/soundbox` → **Power on**.
   - Second tab: `http://localhost:3000/console`.
   - Third tab: `http://localhost:3000/demo` (the presenter controls).
   - `http://localhost:3000/chats` (simulated WhatsApp) and `http://localhost:3000/calls` (voice calls; must be **localhost** on the laptop so the browser allows the microphone; headphones help in a noisy hall).
6. **Reset any time:**
   - long-press the footer on the app's Home screen;
   - or Console → Presenter tools;
   - or `POST /api/demo/reset`.

**Public demo URL (laptop + one tunnel):** stop `next dev`, then run `./deploy.ps1`. It builds the merchant app for the web (served at `/app`), builds and starts the web server in production mode, starts the backend if needed, opens a Cloudflare Tunnel on port 3000 and prints the URL. The web server proxies `/api`, `/ws`, `/static` and `/mcp` to the backend, so one URL serves everything. By default it is a quick tunnel (`https://<random>.trycloudflare.com`, no account), and the URL changes on every restart. For a fixed URL on your own Cloudflare domain, do the one-time `cloudflared tunnel login`, `cloudflared tunnel create munimji` and `cloudflared tunnel route dns munimji munimji.example.com`, then run `./deploy.ps1 -Tunnel munimji -Hostname munimji.example.com`. Use `-SkipBuild` for a quick restart. The URL works only while the laptop is on and online. Anyone with the URL can use the sandbox (reset, scenarios, MCP), so set your own `MCP_TOKEN` in `.env` before sharing it.

**Tests** (with the backend running; all pass):
- `backend/tests/smoke_test.py`: the full flow, plus a real MCP client session.
- `backend/tests/demo_flow_test.py`: the exact stage demo (what-ifs, udhaar-only approval, the gap shrinking per payment, the stale-bank failure mode).
- `backend/tests/live_test.py`: the live shop day, 16 checks.
- `backend/tests/insights_test.py`: Hisaab, Salah, narration in 3 languages, pre-activation lock.
- `backend/tests/privacy_test.py`: Soundbox privacy rules.
- `backend/tests/story_test.py`: the demo story, shop hours, Len-Den, today's sales, the phone channel and one real audio turn (18 checks, ~1 LLM turn).
- `backend/tests/calls_whatsapp_test.py`: WhatsApp delivery/ticks/payments/replies, call policy, guardrails, consent, spoken dates, the Bolo link dialog without an LLM, Twilio TwiML (37 checks, uses no LLM tokens).
- `backend/tests/evals.py`: 39 voice-answer evals.
- `backend/tests/ocr_eval.py`, `groq_test.py`: OCR, agent and voice clips.

**MCP Inspector:** run `npx @modelcontextprotocol/inspector`, then connect over Streamable HTTP to `http://localhost:8000/mcp/` with the header `Authorization: Bearer munimji-demo-token`.

---

## 11. Likely questions (more in [MUNIMJI_PLAN.md §15](MUNIMJI_PLAN.md))
- **"Paytm already has an AI Soundbox and a khata."** Both look at the past and at Paytm's QR. Munimji sees all the money with consent, forecasts 14 days, plans the fix, and acts only on "Haan, karo". It would run on them, not replace them.
- **"Paytm already predicts delinquency."** Yes, inside its risk team. Munimji is the merchant-facing CFO Paytm promised, and it sees money Paytm can't (other UPI, cash, payables).
- **"Will merchants share bank data?"** AA is consent-based (310M+ linked accounts). The value is explicit: an earlier warning, his own udhaar back, safer offers. Coverage is always shown.
- **"Isn't this pushing loans?"** Non-loan steps come first; credit only within R3; we demo the AI refusing a loan.
- **"Does the LLM hallucinate money?"** Numbers come only from tools, R8 strips unsupported sentences, and the drivers are computed. 39/39 evals, zero invented ₹.
- **"What does it cost at 1.6 crore merchants?"** Daily CPU forecasts (0.4 s each), most answers with no LLM call, and cached audio.
- **"Is the data or the payment real?"** The documents, weather, festivals and facts are real. The merchants and payments are a calibrated sandbox, labelled as such. No Paytm private data is used.

---

## 12. Repo map
```
backend/   FastAPI app (app/): main, live (shop day), insights, tips, explain, tools + MCP server,
           services (forecast, diagnosis, policy, planner, ocr, voice, intent, rag, llm);
           data_gen/ (simulator, seed); tests/
web/       Next.js: /soundbox, /q (Scan & Pay), /pay/[id] (udhaar link), /console, /demo (presenter)
mobile/    Expo app: Home, Munimji, Hisaab, Udhaar, Bolo (tabs); onboard, scan, salah, privacy
data/      research facts, calendar, weather, calibration, lending, docs (real khata/bill photos), rag, generated/
context/   project context files (overview, architecture, UI, standards, progress)
MUNIMJI_PLAN.md   full product and pitch · DEMO_SCRIPT.md   stage script
```

---

## 13. Glossary
The terms we use, what each one means, and where it shows up in Munimji.

For **how the key techniques actually work**, step by step with Rahul's numbers, see [MUNIMJI_PLAN.md §9b](MUNIMJI_PLAN.md). It covers:
- the three WCM levers;
- quantiles, Chronos-2 and covariates;
- Monte Carlo (how "86% chance" is calculated);
- MAPE and backtesting;
- LightGBM + SHAP and two-reader OCR;
- grounding, the approval interrupt and FOIR;
- MCP, RAG and Account Aggregator.

### Finance: what Munimji manages
| Term | Meaning | In Munimji |
|---|---|---|
| **Working capital management (WCM)** | Managing short-term money (cash, receivables, payables, stock) so a business can always pay its bills on time | The whole product: forecast the gap, then fix it |
| **Working capital** | Current assets minus current liabilities: the money tied up in running the shop day to day | Cash in hand + bank + udhaar owed to Rahul − bills he owes |
| **Liquidity / cash-flow gap (shortfall)** | A day when the money going out is more than the cash available, even if the business is profitable | "Thursday ₹11,408 short" |
| **Accounts receivable** | Money customers owe the business | Udhaar in the khata (₹8,500) |
| **Accounts payable** | Money the business owes suppliers and landlords | Distributor, dairy, rent |
| **DSO / DPO** | Days sales outstanding: how long customers take to pay. Days payables outstanding: how long the business takes to pay suppliers. | Collecting udhaar lowers DSO; splitting a supplier bill raises DPO |
| **Cash conversion cycle (CCC)** | Days of inventory + DSO − DPO: how long cash is stuck before it comes back | What Munimji shortens |
| **Liquidity buffer** | A safety cushion kept above zero | The "bad case" the plan covers |
| **Cash-flow forecasting** | Predicting daily money in and out over a horizon | 14 days, every day |

### Lending and payments
| Term | Meaning | In Munimji |
|---|---|---|
| **Cash-flow-based lending** | Lending decided on a business's actual inflows rather than collateral or a credit score alone | Loans sized from the forecast's low case |
| **Debt-service capacity / FOIR** | How much of income can safely go to repayments (fixed obligations to income ratio) | R3: repayments ≤ 35% of low-case income |
| **Working-capital loan / bridge loan** | A short loan that covers a timing gap until expected money arrives | Chhota Credit ₹5,000 / 7 days; Stock-up ₹50,000 / 45 days |
| **EDI** | Equated daily instalment: a loan repayment deducted daily from settlements | Rahul's ₹950 a day |
| **DPD / delinquency** | Days past due; a loan 90+ DPD is seriously delinquent | Micro-business delinquency 2.2% |
| **DLG** | Default loss guarantee: the platform covers part of the lender's losses (RBI cap 5%) | Why Paytm gains from fewer defaults |
| **KFS / APR** | Key fact statement: RBI-mandated summary of a loan's total cost. Annual percentage rate. | Shown before any loan (R6) |
| **Cooling-off period** | Days after taking a digital loan when the borrower can exit without penalty (≥1 day) | R6 |
| **Early warning system (EWS)** | Signals that a borrower may default, raised before it happens | The console's worklist |
| **Underwriting** | Deciding whether and how much to lend | Better with 70–100% data coverage |
| **P2M / GMV** | Person-to-merchant UPI payments / gross merchandise value processed | Udhaar links add GMV on Paytm rails |
| **T+1 settlement** | Merchant money credited the next working day | An input to the forecast |
| **Account Aggregator (AA), FIP / FIU** | RBI's consent framework for sharing financial data; FIP = data holder (bank), FIU = data user | How Munimji sees other UPI and card money |
| **Consent artefact** | The machine-readable record of what was shared, why and for how long | Stored per consent; revocable |
| **DPDP Act 2023** | India's data-protection law: purpose-limited, revocable consent | Consent rules and data minimisation |

### AI and engineering
| Term | Meaning | In Munimji |
|---|---|---|
| **Agentic AI / autonomous agent** | AI that plans, takes actions through tools and checks results, not just answers | Plan → approve → execute → verify |
| **Human-in-the-loop (HITL)** | A person must approve before the AI acts | "Haan, karo"; lender approval for restructuring |
| **LangGraph interrupt** | A pause point in an agent graph that waits for human input, then resumes | The approval step |
| **MCP (Model Context Protocol)** | An open standard for exposing tools and data to AI agents | 15 tools mapping to Paytm/partner APIs |
| **Time-series foundation model, zero-shot** | A model pre-trained on many time series that forecasts new ones without retraining | Chronos-2 |
| **Covariates** | Extra inputs that explain a series, known in advance or observed | Festivals, salary week, weekday, rain |
| **Probabilistic forecast, quantiles (P10/P50/P90)** | A range of outcomes with probabilities instead of one number | The forecast band and "86% chance" |
| **Monte Carlo simulation** | Running thousands of random scenarios to estimate a probability | Chance of running short each day |
| **MAPE** | Mean absolute percentage error: average forecast error | 18.9% vs 38.1% baseline |
| **Backtest** | Testing a forecast on past data it hasn't seen | 9 backtests |
| **LightGBM / SHAP** | A fast gradient-boosted tree model / a method that explains each prediction feature by feature | Merchant diagnosis with top reasons |
| **OCR / VLM** | Optical character recognition / vision-language model that reads images | Khata and bill scans |
| **STT / TTS / VAD** | Speech-to-text / text-to-speech / voice-activity detection | Whisper, Edge TTS, wake word |
| **RAG** | Retrieval-augmented generation: the AI answers from retrieved documents | Loan terms, RBI rules |
| **Guardrails, deterministic** | Fixed rules in code (not AI) that always give the same result | R1–R9 policy engine |
| **Hallucination / grounding** | AI stating things that aren't true / tying every claim to source data | R8: every ₹ must come from a tool |
| **Prompt injection** | Text that tries to trick an AI into ignoring its rules | 6/6 attack evals blocked |
| **Open weights** | Models whose weights are public, so they can be self-hosted | gpt-oss, Qwen, Chronos-2, Whisper |

*Prototype for the Paytm Build for India AI Hackathon. Not affiliated with or endorsed by Paytm. All merchant data is synthetic. Lender names are fictional.*
