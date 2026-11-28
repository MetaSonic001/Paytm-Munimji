# Paytm Munimji

## Overview

Munimji is an AI cash-flow manager for small Indian shopkeepers, built for the Paytm Build for India AI Hackathon (Mumbai, 29 Nov 2026, Track 3: Autonomous AI Teammates).

It lives on the Paytm Soundbox and in the Paytm for Business app. With the merchant's consent it looks at all of their money: Paytm payments, other UPI and bank credits (Account Aggregator), cash spoken in by voice, and the khata/supplier bills scanned by camera. It forecasts the next 14 days, warns before money runs short, and fixes it with the merchant's approval: collecting udhaar via payment links, re-timing supplier payments, or offering right-sized credit from Paytm's lending partners. A console gives Paytm and lenders a portfolio view with explainable diagnoses and human-approval cases.

Origin: our first idea (an early-warning tool for Paytm's risk team) only saw Paytm's slice of the money and acted *on* the merchant. Munimji is the improved version: merchant-first, consent-based, whole-money view.

## Goals

1. Show, end to end and live, a merchant being warned of a shortfall and closing it without new debt.
2. Show that every number is explainable (forecast drivers, SHAP reasons, policy rules).
3. Show Paytm how to adopt it: MCP tools that map 1:1 to Paytm/partner APIs.

## Demo scenario

Rahul Sharma, **Rahul General Stores, Borivali West, Mumbai** (kirana). Today = Sat 28 Nov 2026 (post-Diwali dip). Rent ₹18,000 due 1 Dec, dairy ₹6,800 due 2 Dec, distributor ₹24,600 due 3 Dec. Daily Paytm loan repayment ₹950. Nine customers owe ₹14,200 udhaar. Munimji predicts Thursday 3 Dec will be ~₹8,000 short.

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

### Paytm / lender console (web)
- Portfolio with diagnosis + SHAP reasons (seasonal, rain, device, QR diversion, temporary, genuine decline, growth)
- Cases for human/lender decision with evidence pack
- Impact (simulation, labelled) and live agent trace

## Scope

### In Scope
- One Expo app, one Next.js web app (/soundbox, /pay/[id], /console), one FastAPI backend with an embedded MCP server
- Synthetic, calibrated data; demo-ready seeded state

### Out of Scope
- Real Paytm/AA/lender integrations, real money movement, auth beyond a demo token
- AI4Bharat / Sarvam / local LLMs (future scope)

## Success Criteria

1. The demo flow above runs end to end on a phone (Expo Go) + laptop in under 8 minutes.
2. A payment on a second phone triggers a Soundbox announcement and forecast update within ~2 s.
3. The MCP server is usable from MCP Inspector.
4. Works without a Groq key in degraded mode (no voice/LLM), fully with one.
