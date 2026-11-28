# Munimji data spec: what to collect and in what format

Munimji runs on synthetic data **calibrated to real public numbers**. More real data makes the forecasts sharper and the pitch harder to argue with. Drop new files in the folders below and run `python -m data_gen.seed` (full) from `backend/`.

All CSVs: UTF-8, header row, dates `YYYY-MM-DD`, money in rupees as plain numbers (no ₹, no commas).

| # | What | File | Columns / format | Used for |
|---|---|---|---|---|
| A | **Facts with sources** (every number on stage) | `data/research/facts.csv` | `fact_id, statistic, value, unit, as_of_date, source_name, source_url, notes` | Console "Impact & evidence", README, pitch |
| B1 | Festival / holiday calendar | `data/calendar/festivals.csv` | `date, name, region, type(festival\|holiday\|wedding_season\|salary_week), intensity(1-3), days_before_effect, days_after_effect, verify_note` | Simulator + forecast covariates |
| B2 | Weather (already fetched, real) | `data/weather/mumbai_borivali_daily.csv` | `date, precip_mm, temp_max_c, temp_min_c, source` | Simulator + forecast covariate |
| C | Calibration parameters | `data/calibration/params.csv` | `param, category, value, low, high, source_url` (`field_survey` allowed) | Simulator realism |
| D1 | Real khata photos (names changed, with permission) | `data/docs/khata/*.jpg` + same-name `*.json` | JSON: `{"entries":[{"date":"","name":"","name_devanagari":"","amount":0,"type":"given\|paid"}]}` | OCR accuracy scoring, live demo |
| D2 | Real supplier bills (GSTIN blurred) | `data/docs/bills/*.jpg` + `*.json` | `{"supplier":"","invoice_no":"","invoice_date":"","due_date":"","amount":0,"gstin":""}` | OCR scoring, demo |
| E | Voice samples (real shopkeepers) | `data/voice/*.m4a\|mp3\|webm` + `voice_labels.csv` | `file, language, transcript, intent, amounts, note` | Speech-to-text accuracy |
| F | Lender products (public loan pages) | `data/lending/products.json` | `[{id, lender, product, min_amount, max_amount, tenor_days, apr_pct, processing_fee_pct, repayment, cooling_off_days, prepayment}]` | Offers, KFS, RAG |
| G | Merchant interviews (strongest proof) | `data/research/interviews.csv` | `shop_type, area, digital_share_pct, udhaar_customers, udhaar_amount, biggest_cash_problem, would_use(1-5), quote` | Pitch evidence |
| H | RAG knowledge (write in your own words) | `data/rag/*.md` | Markdown with `## headings` | Agent answers about loans, rules, FAQ |

Most valuable next: **G (10 real interviews)**, **D1 (5 real khata photos)**, **E (20 voice clips)**, and the `udhaar_share_of_sales_pct` row in C. No public 2026 survey exists for it, so field data beats any number we can cite.

Already present: real Open-Meteo weather (Jun 2025 → Dec 2026), 2025–26 festivals (2026 dates marked "verify"), 24 sourced facts, 22 calibration params, 3 fictional demo lenders, 2 rendered khata pages + 2 bills with ground truth, 4 synthetic voice test clips.
