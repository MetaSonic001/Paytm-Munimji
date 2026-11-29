# Paytm Munimji

## Overview

Munimji is an AI cash-flow manager for small Indian shopkeepers, built for the Paytm Build for India AI Hackathon (Mumbai, 29 Nov 2026, Track 3: Autonomous AI Teammates).

It lives on the Paytm Soundbox and in the Paytm for Business app. With the merchant's consent it looks at all of their money: Paytm payments, other UPI and bank credits (Account Aggregator), cash spoken in by voice, and the khata/supplier bills scanned by camera. It forecasts the next 14 days, warns before money runs short, and fixes it with the merchant's approval: collecting udhaar via payment links, re-timing supplier payments, or offering right-sized credit from Paytm's lending partners. A console gives Paytm and lenders a portfolio view with explainable diagnoses and human-approval cases.

In finance terms it is **agentic working capital management (WCM)** for micro-merchants: forecast the liquidity gap, then close it through receivables collection, payables re-timing and, last, cash-flow-based credit within debt-service limits. Docs use these terms with plain meanings (glossary in README §13).

Munimji also works as a teammate: it offers and sends udhaar links in conversation, shows them on a simulated WhatsApp (`/chats`), and makes and takes guarded voice calls (`/calls`) with Rahul, his customers, suppliers and bulk buyers.

Origin: our first idea (an early-warning tool for Paytm's risk team) only saw Paytm's slice of the money and acted *on* the merchant. Munimji is the improved version: merchant-first, consent-based, whole-money view.

## Goals

1. Show, end to end and live, a merchant being warned of a shortfall and closing it without new debt.
2. Show that every number is explainable (forecast drivers, SHAP reasons, policy rules).
3. Show Paytm how to adopt it: MCP tools that map 1:1 to Paytm/partner APIs.

## Demo scenario

Rahul Sharma, **Rahul General Stores, Borivali West, Mumbai** (kirana). Today = Sat 28 Nov 2026 (post-Diwali dip). Rent ₹18,000 due 1 Dec, dairy ₹8,990 due 2 Dec, distributor ₹28,214 (handwritten bill, due date assumed 3 Dec). Daily Paytm loan repayment ₹950. Five customers owe ₹8,500 udhaar (real handwritten khata page). Munimji predicts Thursday 3 Dec will be ~₹11,408 short (86%).

## Core User Flow

1. Rahul activates Munimji: language, consent (Paytm data + bank via AA), coverage meter.
2. Scans his khata page and a supplier bill → udhaar and payables extracted, confirmed.
3. Speaks today's cash ("aaj 4,200 cash aaya…").
4. Sees the 14-day forecast and the Thursday shortfall with reasons.
5. Approves a plan: send udhaar payment links (non-credit first); a credit offer appears only if needed.
6. A customer pays a link on their phone → Soundbox announces → forecast updates live.
7. Paytm/lender console: portfolio diagnoses with reasons, a case needing human approval, impact (simulated).

## Features

### Merchant (Expo app + Soundbox)
- Activation + consent + coverage meter
- Khata / bill scan (OCR → LLM → confirm)
- Voice: "Suno/Hey Munimji" hands-free on the Soundbox + push-to-talk in the app; deterministic rule-based answers from tool data (LLM only to normalise / open questions); streamed Edge TTS
- 14-day forecast with shortfall probability and drivers
- Plan with approvals; udhaar payment links; responsible credit offer (KFS, cooling-off)

### Soundbox privacy
- Munimji never speaks money or customer names in front of customers: only in the merchant's chosen "Munimji time" (default before opening and after closing), or after "Speak now". Otherwise a neutral line and the details on the phone. Chosen at onboarding, changeable in settings.

### Paytm "Merchant Health" console (web, for Paytm risk ops and lending partners)
Jobs, one view each:
- Overview: book KPIs (sales, Paytm share, loan book, exposure at risk, borrowers missing EDI), sales by channel, triage result, missed repayments per day, live pilot merchant
- Worklist: merchants needing a human, by priority (P1–P3), queue and owning team (lender review, cash-flow plan, device service, QR re-engagement, credit offer)
- Merchant 360: sales by channel, repayment strip, diagnosis + SHAP, Munimji activity, responsible-lending check
- Lender reviews: evidence pack and human decision; Model quality (backtest, diagnosis accuracy, voice evals, projected impact labelled as simulation); Audit log of agent tool calls
- Sandbox badge: the book is synthetic (1,206 merchants, 408 loans) calibrated to public figures; presenter tools are tucked in the sidebar

## Paytm today vs Munimji

| | Paytm today | Munimji adds |
|---|---|---|
| Soundbox | Payment announcements; AI Soundbox (Oct 2025) answers questions about Paytm payments and business summaries in 11 languages | Forecasts the next 14 days, plans and acts with approval, privacy rules for speaking in front of customers |
| Money it sees | Paytm QR only (~35% for Rahul) | With AA consent + voice + scans: other UPI, card, bank, cash, paper khata, supplier bills (~70–100%) |
| Udhaar | Business Khata: manual entries, SMS/WhatsApp reminders, payment links | Reads the handwritten khata page, ranks who to collect from by the cash gap, sends links only after "Haan, karo" |
| Loans | Partner loans offered in the app | Loans last: non-loan fixes first, refuses unaffordable credit (R4–R6), lender console for early warning |
| Language | App mostly English; AI Soundbox speaks 11 languages | Whole app in Hindi/Marathi/English, every screen readable aloud (Suniye) |

Before activation the app shows only what Paytm already has (Paytm QR sales); every Munimji feature is locked in the app and refused by the server until the merchant activates and consents.

## Scope

### In Scope
- One Expo app, one Next.js web app (/soundbox, /q, /pay/[id], /console, /demo), one FastAPI backend with an embedded MCP server
- Synthetic, calibrated data; demo-ready seeded state

### Out of Scope
- Real Paytm/AA/lender integrations, real money movement, auth beyond a demo token
- AI4Bharat / Sarvam / local LLMs (future scope)

## Success Criteria

1. The demo flow above runs end to end on a phone (Expo Go) + laptop in under 8 minutes.
2. A payment on a second phone triggers a Soundbox announcement and forecast update within ~2 s.
3. The MCP server is usable from MCP Inspector.
4. Works without a Groq key in degraded mode (no voice/LLM), fully with one.
