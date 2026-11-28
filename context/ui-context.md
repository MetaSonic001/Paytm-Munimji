# UI Context

## Theme

Light theme in Paytm's visual language: white and very light blue surfaces, Paytm navy headers, Paytm light blue as the primary accent, rounded cards, generous spacing, large rupee numbers. Hindi/Marathi copy in Devanagari where shown to the merchant. The Soundbox page is a dark, photoreal-ish device render.

## Colors

| Role | Token | Value |
|---|---|---|
| Page background | `bg` | `#F5F9FC` |
| Surface | `surface` | `#FFFFFF` |
| Tint surface | `tint` | `#E8F7FD` |
| Primary text | `text` | `#0B1F3A` |
| Muted text | `muted` | `#5B6B7F` |
| Paytm blue (accent) | `blue` | `#00BAF2` |
| Paytm navy | `navy` | `#002E6E` |
| Border | `border` | `#E3EBF2` |
| Danger | `danger` | `#E5484D` |
| Warning | `warn` | `#F5A524` |
| Success | `success` | `#12A150` |

Sources disagree by one digit (#00B9F1 vs #00BAF2, #002E6E vs #042E6F); we use #00BAF2 / #002E6E.

Mobile tokens live in `mobile/src/theme.ts`; web tokens in `web/app/globals.css` as CSS variables. No hard-coded hex outside those files.

## Typography

| Role | Font |
|---|---|
| UI | System font on mobile (SF/Roboto); Inter on web |
| Devanagari | System (Noto Sans Devanagari on Android) |
| Numbers | Tabular figures where alignment matters |

## Border Radius

| Context | Value |
|---|---|
| Chips / small | 8 |
| Cards | 16 |
| Sheets / modals | 24 (top corners) |

## Component Library

- Mobile: React Native core + react-native-svg (charts drawn by hand), @expo/vector-icons (Ionicons). No heavy UI kit.
- Web: Tailwind CSS. Simple local components; no shadcn generation needed.

## Layout Patterns

- Mobile: navy header with shop, yesterday's sales (sparkline, change vs same weekday, channel chips with 🔒 for unshared channels) → cards. Bottom tabs: Home, Munimji (forecast + plan), Hisaab (sales insights + payments due), Udhaar, Bolo (voice). Modals: onboard, scan, privacy, salah (suggestions).
- Mobile language: header switch हिंदी · मराठी · EN (saved to the server). Hindi/Marathi titles carry a small English line. Every main screen has a blue **Suniye / ऐका / Listen** pill; the narration plays aloud and shows in a navy bar above the tab bar (merchant's language + small English). Axis labels use full rupees (₹20,000), callouts use words (₹11 हज़ार कम).
- Mobile charts: `mobile/src/ui/charts.tsx` (SalesColumns stacked by channel with 2px gaps and rounded data ends, WeekdayBars, MixBar, Sparkline, Delta). Series colours `SERIES` in theme.ts = web console palette (Paytm #2A78D6, other UPI & card #EB6834, cash #1BAF7A). Tap a mark to read its value; values in text ink.
- Web console: left sidebar (Overview, Worklist, Lender reviews, Model quality, Audit log; presenter tools at the bottom), sticky top bar with "Sandbox" badge, hash routes (#worklist, #merchant/<id>). Light grey page (#f6f8fa), white bordered panels (rounded-xl, border-line), stat tiles, dense sortable-style tables.
- Charts (web/components/charts.tsx, dependency-free SVG, per the dataviz rules): one y-axis, recessive grid, 2px lines, legend for >=2 series, crosshair tooltip, 7-day average default with a Daily toggle. Channel colours (validated, CVD-safe order): Paytm #2a78d6, other UPI/cards #eb6834, cash #1baf7a. Status colours with icon + label only: good #0ca30c, warning #fab219, serious #ec835a, critical #d03b3b, neutral #8a94a3. Indian number formats (₹ L / Cr).
- Mobile forecast: 14-day risk calendar (safe/tight/short by P(short), dot = big payment) above the chart; ₹ axis, dashed ₹0 line, navy gradient above / red below ₹0, P10–P90 band, value bubble; tap a day for its breakdown (expected sales, each payment, rain, bad/good day).
- Soundbox: centered device, full-screen dark backdrop, "tap to power on" (audio unlock).
- Pay page: Paytm-style checkout card, single "Pay" action.

## Icons

Ionicons (mobile), inline SVG / lucide-like strokes on web.
