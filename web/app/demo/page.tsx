"use client";
/** Presenter control: trigger real-world events during the demo and watch money, the forecast and the ledger move live. */
import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { get, inr, post, useEvents, webUrl, Wordmark } from "@/lib/api";

type Sc = { id: string; title: string; detail: string; say: string; needs?: string };
const ACTS: { name: string; hint: string; items: Sc[] }[] = [
  {
    name: "1 · A normal morning", hint: "Money comes in from every side. Paytm only hears its own QR.",
    items: [
      { id: "rush", title: "Morning rush", detail: "8 customers pay on the Paytm QR with GPay, PhonePe, BHIM… over ~20 s. Soundbox announces each; today's sales climb on the phone.", say: "Any UPI app pays the Paytm QR. Every rupee lands in Rahul's live ledger." },
      { id: "other_qr", title: "PhonePe QR payment ₹1,250", detail: "Paid on Rahul's other QR. No Paytm Soundbox line. Munimji sees it only because Rahul linked his bank (AA).", say: "Paytm alone would never see this. With consent, Munimji does." },
      { id: "cash_sale", title: "Cash sale ₹800", detail: "Cash goes into the drawer. Munimji counts it only after Rahul tells it by voice (Bolo).", say: "Cash is invisible until he says it: 'aaj 4200 cash aaya'." },
    ],
  },
  {
    name: "2 · Trouble arrives", hint: "Each event recomputes the next 14 days and alerts Rahul privately.",
    items: [
      { id: "bill", title: "Supplier bill ₹28,214 due Thu", detail: "Same as scanning the handwritten Shree Ganesh bill. Creates Thursday's gap.", say: "One bill turns a normal week into a ₹11,000 hole on Thursday." },
      { id: "expense", title: "Surprise: fridge repair ₹6,500", detail: "Paid by UPI from the bank. Gap grows; a private alert goes to the phone.", say: "Real life: the fridge breaks. Munimji updates Thursday in seconds." },
      { id: "rain", title: "IMD heavy-rain alert", detail: "Tomorrow and Monday: fewer customers (sales −32% / −22%). Forecast and the calendar show the alert.", say: "Mumbai rain means empty aisles. Munimji plans for it before it happens." },
    ],
  },
  {
    name: "3 · Fixing it", hint: "In the app: Munimji tab → Make a plan → Haan, karo. Or Udhaar → Send payment links.",
    items: [
      { id: "pay_udhaar", title: "Next customer pays udhaar", detail: "Pays the oldest open payment link (or scan the request QR on the Soundbox standee). Gap shrinks live.", say: "Ramesh pays from his own phone. Thursday's gap drops in front of you.", needs: "Links must be sent first (plan or Udhaar tab)." },
      { id: "udhaar_given", title: "New udhaar: Sunil ₹1,150", detail: "A regular takes groceries on credit. Added to the khata; can be collected with a link later.", say: "Udhaar is how kiranas keep customers. Munimji just makes sure it comes back." },
    ],
  },
  {
    name: "4 · Growth needs a loan", hint: "When non-loan steps are not enough, Munimji suggests the right loan, and checks it is affordable.",
    items: [
      { id: "bulk_order", title: "Wedding order ₹72,000", detail: "Sharma Caterers pays on delivery Mon 7 Dec, but Rahul must pay ₹52,000 for stock by Fri 4 Dec. Plan now includes a Festival Stock-up Loan, repayable early when the caterer pays.", say: "This is good business that needs working capital for 3 days. Loans last, but when needed, the right one." },
    ],
  },
];

export default function Demo() {
  const [f, setF] = useState<any>(null);
  const [today, setToday] = useState<any>(null);
  const [m, setM] = useState<any>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [log, setLog] = useState<string[]>([]);
  const [qr, setQr] = useState<{ url: string; img: string } | null>(null);

  const load = () => Promise.all([get("/api/forecast"), get("/api/live/today"), get("/api/merchant")])
    .then(([a, b, c]) => { setF(a); setToday(b); setM(c); }).catch(() => {});
  useEffect(() => {
    load();
    get("/api/live/shop").then(async (s) => setQr({ url: webUrl(s.qr_url), img: await QRCode.toDataURL(webUrl(s.qr_url), { margin: 1, width: 280 }) })).catch(() => {});
  }, []);
  useEvents((e) => {
    if (["txn", "forecast_updated", "payment_received", "demo_reset", "activated", "connected", "links_sent"].includes(e.type)) load();
    if (e.type === "alert" || e.type === "munimji_note") setLog((l) => [e.payload.text, ...l].slice(0, 6));
  });

  const run = async (id: string) => {
    setBusy(id);
    try { const r = await post(`/api/scenario/${id}`); if (r?.note) setLog((l) => [r.note, ...l].slice(0, 6)); }
    catch (e: any) { setLog((l) => [`⚠ ${String(e.message).slice(0, 140)}`, ...l].slice(0, 6)); }
    finally { setBusy(null); load(); }
  };
  const reset = async (mode: "story" | "blank" = "story") => { if (confirm(mode === "story" ? "Reset to the demo story? (Munimji off; Shree Ganesh bill + khata page 1 recorded; Arif's link unpaid for 4 days)" : "Reset Rahul to a brand-new merchant with nothing recorded?")) { await post(`/api/demo/reset?mode=${mode}`); setLog([]); load(); } };

  const sf = f?.shortfall;
  const active = !!m?.profile?.activated;
  return (
    <main className="min-h-screen bg-bg px-4 py-6 text-ink sm:px-8">
      <div className="mx-auto max-w-6xl">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3"><Wordmark size={26} /><div><div className="text-lg font-black">Live demo control</div><div className="text-xs text-muted">Sandbox · every event goes through the real ledger → forecast → app path</div></div></div>
          <div className="flex gap-2">
            <a href="/soundbox" target="_blank" className="rounded-lg border border-line bg-white px-3 py-2 text-sm font-bold text-navy">Open Soundbox</a>
            <a href="/console" target="_blank" className="rounded-lg border border-line bg-white px-3 py-2 text-sm font-bold text-navy">Open console</a>
            <a href="/chats" target="_blank" className="rounded-lg border border-line bg-white px-3 py-2 text-sm font-bold text-navy">💬 WhatsApp</a>
            <a href="/calls" target="_blank" className="rounded-lg border border-line bg-white px-3 py-2 text-sm font-bold text-navy">📞 Calls</a>
            <button onClick={() => reset("story")} className="rounded-lg bg-white px-3 py-2 text-sm font-bold text-danger ring-1 ring-danger/30">Reset: demo story</button>
            <button onClick={() => reset("blank")} className="rounded-lg bg-white px-3 py-2 text-sm font-bold text-muted ring-1 ring-line">Reset: blank</button>
          </div>
        </div>

        <div className="mt-5 grid gap-4 lg:grid-cols-[1fr_340px]">
          <div className="flex flex-col gap-5">
            {!active && <div className="card border-l-4 border-blue p-4 text-sm">Rahul has not activated Munimji yet: payments still update Paytm&apos;s own numbers, but forecasts, plans and alerts start after <b>Activate Munimji</b> on the phone.</div>}
            {ACTS.map((a) => (
              <section key={a.name}>
                <div className="text-sm font-black text-navy">{a.name}</div>
                <div className="mb-2 text-xs text-muted">{a.hint}</div>
                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                  {a.items.map((s) => (
                    <div key={s.id} className="card flex flex-col p-4">
                      <div className="font-extrabold">{s.title}</div>
                      <div className="mt-1 flex-1 text-xs leading-relaxed text-muted">{s.detail}</div>
                      <div className="mt-2 rounded-lg bg-tint p-2 text-xs text-navy">Say: “{s.say}”</div>
                      {s.needs && <div className="mt-1 text-[11px] text-muted">{s.needs}</div>}
                      <button onClick={() => run(s.id)} disabled={busy !== null}
                        className="mt-3 rounded-lg bg-blue py-2 text-sm font-extrabold text-white disabled:opacity-50">{busy === s.id ? "Running…" : "Run"}</button>
                    </div>
                  ))}
                </div>
              </section>
            ))}
          </div>

          <aside className="flex flex-col gap-4 lg:sticky lg:top-4 lg:self-start">
            <div className="card p-4">
              <div className="text-xs font-bold text-muted">MONEY WITH RAHUL NOW</div>
              <div className="text-3xl font-black">{active && f?.opening_balance != null ? inr(f.opening_balance) : "—"}</div>
              <div className="mt-3 text-xs font-bold text-muted">NEXT 14 DAYS</div>
              {!active ? <div className="text-sm text-muted">Munimji not activated</div>
                : sf ? <div className="pop" key={sf.gap_p50}><span className="text-3xl font-black text-danger">{inr(sf.gap_p50)}</span> <span className="text-sm text-muted">short on {sf.weekday} {sf.date.slice(8)}/{sf.date.slice(5, 7)} · {Math.round(sf.probability * 100)}%</span></div>
                  : <div className="text-xl font-black text-success">Safe ✓</div>}
            </div>
            <div className="card p-4">
              <div className="flex items-baseline justify-between"><div className="text-xs font-bold text-muted">TODAY SO FAR ({today?.visible_channels?.includes("other_upi") ? "all linked" : "Paytm QR only"})</div><div className="text-xs text-muted">{today?.count ?? 0} sales</div></div>
              <div className="text-2xl font-black">{inr(today?.sales ?? 0)}</div>
              <div className="mt-2 max-h-64 overflow-auto">
                {(today?.txns ?? []).slice(0, 12).map((t: any) => (
                  <div key={t.id} className="flex justify-between border-b border-line py-1.5 text-sm">
                    <span className="text-muted">{t.time} · {t.kind === "udhaar_repay" ? `${t.payer} (udhaar)` : t.kind === "expense" ? t.note : t.app || t.channel}</span>
                    <span className={`font-bold ${t.direction === "out" ? "text-danger" : "text-success"}`}>{t.direction === "out" ? "−" : "+"}{inr(t.amount)}</span>
                  </div>
                ))}
              </div>
            </div>
            {qr && (
              <div className="card p-4 text-center">
                <div className="text-xs font-bold text-muted">CUSTOMER QR · scan with any phone on this Wi-Fi</div>
                <img src={qr.img} alt="Shop QR" className="mx-auto mt-2 h-44 w-44" />
                <div className="break-all text-[11px] text-muted">{qr.url}</div>
              </div>
            )}
            {log.length > 0 && (
              <div className="card p-4">
                <div className="text-xs font-bold text-muted">WHAT RAHUL&apos;S PHONE GOT</div>
                {log.map((l, i) => <div key={i} className={`mt-2 text-sm ${i === 0 ? "pop" : "opacity-70"}`}>{l}</div>)}
              </div>
            )}
          </aside>
        </div>
      </div>
    </main>
  );
}
