import Link from "next/link";

// Landing page for the deployed demo URL: one place for judges to start.
const items = [
  { href: "/app", t: "Merchant app", who: "Rahul, the shopkeeper", d: "Munimji on the phone: activate, scan khata/bills, 14-day forecast, plan and approve, Hisaab, Bolo (voice). Best on a phone.", ext: true },
  { href: "/soundbox", t: "Soundbox", who: "On the shop counter", d: "The Paytm Soundbox with Munimji's voice. Click Power on; Enable hands-free and say “Suno Munimji”." },
  { href: "/q", t: "Scan & Pay", who: "A customer", d: "Pay the shop's QR from your phone (sandbox: no PIN, no money). Watch the Soundbox and the app update." },
  { href: "/console", t: "Merchant Health console", who: "Paytm risk ops & lenders", d: "Portfolio, worklist, Merchant 360 with SHAP reasons, lender reviews, model quality, audit log." },
  { href: "/demo", t: "Presenter controls", who: "Demo driver", d: "Trigger live-day events (rush, rain, fridge repair, wedding order) and see money and the forecast move." },
  { href: "/chats", t: "WhatsApp (simulated)", who: "Customers' chats", d: "Udhaar reminders Munimji sends and the replies it understands." },
];

const steps = [
  "Open the Merchant app (phone) and the Soundbox (laptop/second tab), then click Power on.",
  "In the app: switch Munimji on (language, Soundbox privacy, bank consent).",
  "Munimji tab: see Thursday's shortfall → Make a plan → tick udhaar → Haan, karo.",
  "Open Scan & Pay on another phone and pay: the Soundbox announces it and Thursday's gap shrinks.",
  "Console: Worklist → Merchant 360 → Lender reviews → Audit log.",
];

export default function Home() {
  return (
    <main className="mx-auto max-w-4xl px-4 py-8 sm:p-10">
      <div className="text-sm font-bold text-blue">PAYTM BUILD FOR INDIA · TRACK 3 · AUTONOMOUS AI TEAMMATES</div>
      <h1 className="mt-2 text-4xl font-black text-navy">Munimji</h1>
      <p className="mt-2 text-lg text-muted">An AI CFO for India&apos;s small shops, on the Paytm Soundbox. <b className="text-ink">Paytm sees the payment. Munimji sees the month.</b></p>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {items.map((i) => {
          const body = (
            <>
              <div className="text-xs font-bold uppercase tracking-wide text-blue">{i.who}</div>
              <div className="mt-1 text-xl font-extrabold text-ink">{i.t} →</div>
              <p className="mt-1 text-sm text-muted">{i.d}</p>
            </>
          );
          const cls = "card block p-5 transition hover:-translate-y-0.5";
          return i.ext
            ? <a key={i.href} href={i.href} className={cls}>{body}</a>
            : <Link key={i.href} href={i.href} className={cls}>{body}</Link>;
        })}
      </div>

      <section className="card mt-6 p-5">
        <div className="text-lg font-extrabold text-ink">Try it in 3 minutes</div>
        <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-muted">
          {steps.map((s) => <li key={s}>{s}</li>)}
        </ol>
        <p className="mt-3 text-sm text-muted">Reset any time: Console → Presenter tools → Reset demo.</p>
      </section>

      <section className="mt-6 text-sm text-muted">
        <p><b className="text-ink">Sandbox.</b> All merchants, balances and payments are synthetic and calibrated to public figures; lender names are fictional; no real money moves. The khata and bill photos, weather and festival data are real.</p>
        <p className="mt-2"><b className="text-ink">Voice</b> needs microphone permission and works best in Chrome. <b className="text-ink">MCP server</b> (15 tools) at <code>/mcp/</code>, bearer token on request.</p>
      </section>
    </main>
  );
}
