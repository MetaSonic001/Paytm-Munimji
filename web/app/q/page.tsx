"use client";
/**
 * What a customer sees after scanning Rahul's Paytm QR with the phone camera (sandbox).
 * Real flow: QR -> any UPI app -> enter amount -> PIN -> merchant's Soundbox announces.
 * Here: amount -> pick an app -> confirm (no PIN is ever asked, no money moves) -> the payment lands in Rahul's live ledger.
 */
import { useEffect, useState } from "react";
import { get, inr, post, Wordmark } from "@/lib/api";

const APPS = [
  { name: "Google Pay", color: "#4285f4", short: "G" },
  { name: "PhonePe", color: "#5f259f", short: "Pe" },
  { name: "Paytm", color: "#00baf2", short: "P" },
  { name: "BHIM", color: "#f47920", short: "B" },
];
const QUICK = [50, 100, 200, 500];

export default function QrPay() {
  const [shop, setShop] = useState<any>(null);
  const [amt, setAmt] = useState("");
  const [stage, setStage] = useState<"amount" | "app" | "paying" | "done">("amount");
  const [app, setApp] = useState(APPS[0]);
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => { get("/api/live/shop").then(setShop).catch(() => setErr("Could not reach the shop. Same Wi-Fi as the laptop?")); }, []);
  const n = Math.round(Number(amt) || 0);

  const pay = async (a: typeof APPS[number]) => {
    setApp(a); setStage("paying"); setErr(null);
    await new Promise((r) => setTimeout(r, 1300));   // the UPI app "processing" moment
    try { setRes(await post("/api/live/qr-pay", { amount: n, app: a.name })); setStage("done"); }
    catch (e: any) { setErr(e.message); setStage("amount"); }
  };

  return (
    <main className="mx-auto min-h-screen max-w-md bg-bg">
      <div className="bg-navy px-5 pb-16 pt-6 text-white">
        <div className="flex items-center justify-between"><Wordmark light size={26} /><span className="text-xs font-semibold text-[#bfe9fb]">UPI · Scan &amp; Pay</span></div>
      </div>
      <div className="-mt-12 px-4 pb-10">
        {err && <div className="card mb-3 p-4 text-sm text-danger">{err}</div>}

        <div className="card p-6">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-tint text-xl font-black text-navy">R</div>
            <div>
              <div className="font-extrabold text-ink">{shop?.shop ?? "Rahul General Stores"}</div>
              <div className="text-sm text-muted">{shop?.area ?? "Borivali West"} · Verified Paytm merchant ✓</div>
            </div>
          </div>

          {stage === "amount" && (
            <>
              <div className="mt-6 text-sm text-muted">Enter amount</div>
              <div className="mt-1 flex items-baseline gap-1 border-b-2 border-blue pb-2">
                <span className="text-4xl font-black text-ink">₹</span>
                <input autoFocus inputMode="numeric" value={amt} onChange={(e) => setAmt(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  placeholder="0" className="w-full bg-transparent text-5xl font-black text-ink outline-none" aria-label="Amount in rupees" />
              </div>
              <div className="mt-3 flex gap-2">
                {QUICK.map((q) => (
                  <button key={q} onClick={() => setAmt(String(q))} className="rounded-full border border-line px-3 py-1.5 text-sm font-bold text-navy">₹{q}</button>
                ))}
              </div>
              <button disabled={n < 1} onClick={() => setStage("app")} className="mt-6 w-full rounded-xl bg-blue py-4 text-lg font-extrabold text-white disabled:opacity-40">
                Proceed to pay {n ? inr(n) : ""}
              </button>
            </>
          )}

          {stage === "app" && (
            <>
              <div className="mt-6 text-sm text-muted">Paying</div>
              <div className="text-4xl font-black text-ink">{inr(n)}</div>
              <div className="mt-5 text-xs font-bold tracking-wide text-muted">PAY USING ANY UPI APP</div>
              <div className="mt-2 flex flex-col gap-2">
                {APPS.map((a) => (
                  <button key={a.name} onClick={() => pay(a)} className="flex items-center gap-3 rounded-xl border-2 border-line px-4 py-3 text-left hover:border-blue">
                    <span className="flex h-9 w-9 items-center justify-center rounded-full text-sm font-black text-white" style={{ background: a.color }}>{a.short}</span>
                    <span className="font-bold text-ink">{a.name}</span>
                    <span className="ml-auto text-xs text-muted">Sandbox</span>
                  </button>
                ))}
              </div>
              <button onClick={() => setStage("amount")} className="mt-3 w-full text-sm text-muted">Change amount</button>
            </>
          )}

          {stage === "paying" && (
            <div className="py-10 text-center">
              <div className="mx-auto flex h-16 w-16 animate-pulse items-center justify-center rounded-full text-xl font-black text-white" style={{ background: app.color }}>{app.short}</div>
              <div className="mt-4 font-bold text-ink">{app.name}</div>
              <div className="text-sm text-muted">Processing {inr(n)}…</div>
            </div>
          )}

          {stage === "done" && (
            <div className="pop py-4 text-center">
              <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-success text-4xl text-white">✓</div>
              <div className="mt-4 text-2xl font-black text-ink">Payment successful</div>
              <div className="mt-1 text-4xl font-black text-success">{inr(n)}</div>
              <div className="mt-2 text-sm text-muted">Paid to {shop?.shop ?? "Rahul General Stores"} via {app.name}</div>
              <div className="mt-4 rounded-xl bg-bg p-3 text-xs text-muted">UPI Ref {res?.ref} · {new Date().toLocaleString("en-IN")}</div>
              <button onClick={() => { setAmt(""); setRes(null); setStage("amount"); }} className="mt-5 w-full rounded-xl border-2 border-blue py-3 font-extrabold text-navy">Pay again</button>
            </div>
          )}
          <div className="mt-4 text-center text-[11px] text-muted">Sandbox payment · no money is debited · no UPI PIN is ever asked</div>
        </div>
      </div>
    </main>
  );
}
