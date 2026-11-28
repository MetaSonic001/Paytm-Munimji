# Munimji web (Next.js)

| Page | For |
|---|---|
| `/soundbox` | The Soundbox and its standee: announcements, wake word, Scan & Pay QR, request QR |
| `/q` | Customer Scan & Pay checkout (sandbox: pick a UPI app, no PIN, no money moves) |
| `/pay/[id]` | Udhaar payment link |
| `/console` | Merchant Health console for Paytm risk ops and lenders |
| `/demo` | Presenter controls for the live shop day |

Run with the backend on port 8000:

```powershell
bun dev
```

Or use `npm run dev`; the site runs on port 3000. Project overview: [../README.md](../README.md).
