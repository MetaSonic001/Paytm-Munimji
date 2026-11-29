"use client";
import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { get, inr, post, Wordmark } from "@/lib/api";

const APPS = ["Paytm UPI", "PhonePe", "Google Pay", "BHIM"];

export default function PayClient() {
  const { id } = useParams<{ id: string }>();
  const back = useSearchParams().get("back");
  const [link, setLink] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [app, setApp] = useState(APPS[0]);
  const [stage, setStage] = useState<"ready" | "paying" | "done">("ready");
  const [txn] = useState(() => "T" + Math.floor(Date.now() / 1000).toString().slice(-8));

  useEffect(() => {
    get(`/api/pay/${id}`).then((l) => { setLink(l); if (l.status === "paid") setStage("done"); }).catch(() => setErr("This payment link is not valid."));
  }, [id]);

  const pay = async () => {
    setStage("paying");
    await new Promise((r) => setTimeout(r, 1100));
    try { await post(`/api/pay/${id}`); setStage("done"); } catch (e: any) { setErr(e.message); setStage("ready"); }
  };

  return (
    <main className="mx-auto min-h-screen max-w-md bg-bg">
      <div className="bg-navy px-5 pb-16 pt-6 text-white">
        <div className="flex items-center justify-between"><Wordmark light size={26} /><span className="text-xs font-semibold text-[#bfe9fb]">🔒 Secure UPI payment</span></div>
      </div>
      <div className="-mt-12 px-4">
        {err && <div className="card p-6 text-danger">{err}</div>}
        {!err && !link && <div className="card p-6 text-muted">Loading…</div>}
        {link && stage !== "done" && (
          <div className="card p-6">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-tint text-xl font-black text-navy">R</div>
              <div>
                <div className="font-extrabold text-ink">{link.shop}</div>
                <div className="text-sm text-muted">{link.area} · Verified Paytm merchant ✓</div>
              </div>
            </div>
            <div className="mt-6 text-sm text-muted">Udhaar for <b className="text-ink">{link.customer}</b></div>
            <div className="mt-1 text-5xl font-black text-ink">{inr(link.amount)}</div>
            <div className="mt-2 rounded-xl bg-tint p-3 text-sm text-navy">
              Namaste {link.customer.split(" ")[0]} ji 🙏 {link.shop} ne yeh link bheja hai. Aaram se chuka dijiye.
            </div>
            <div className="mt-5 text-xs font-bold tracking-wide text-muted">PAY USING</div>
            <div className="mt-2 grid grid-cols-2 gap-2">
              {APPS.map((a) => (
                <button key={a} onClick={() => setApp(a)} className={`rounded-xl border-2 px-3 py-3 text-sm font-bold ${app === a ? "border-blue bg-tint text-navy" : "border-line text-ink"}`}>{a}</button>
              ))}
            </div>
            <button onClick={pay} disabled={stage === "paying"} className="mt-6 w-full rounded-xl bg-blue py-4 text-lg font-extrabold text-white disabled:opacity-60">
              {stage === "paying" ? "Processing…" : `Pay ${inr(link.amount)}`}
            </button>
            <div className="mt-3 text-center text-[11px] text-muted">Sandbox payment · no money is debited from your account</div>
          </div>
        )}
        {link && stage === "done" && (
          <div className="card pop p-8 text-center">
            <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-success text-4xl text-white">✓</div>
            <div className="mt-4 text-2xl font-black text-ink">Payment successful</div>
            <div className="mt-1 text-4xl font-black text-success">{inr(link.amount)}</div>
            <div className="mt-2 text-sm text-muted">Paid to {link.shop} via {app}</div>
            <div className="mt-4 rounded-xl bg-bg p-3 text-xs text-muted">UPI Ref {txn} · {new Date().toLocaleString("en-IN")}</div>
            <div className="mt-4 text-sm text-navy">{link.purpose === "advance" ? "Shukriya! Advance received, your order is confirmed. 🙏" : link.partial ? "Shukriya! Part payment received. 🙏" : "Shukriya! Your udhaar is cleared. 🙏"}</div>
            {back && back.startsWith("/") && !back.startsWith("//") && <a href={back} className="mt-5 inline-block rounded-xl bg-[#008069] px-5 py-2.5 text-sm font-bold text-white">← Back to WhatsApp</a>}
          </div>
        )}
      </div>
    </main>
  );
}
