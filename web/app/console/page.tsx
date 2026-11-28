"use client";
import { useCallback, useEffect, useState } from "react";
import { get, post, useEvents, Wordmark } from "@/lib/api";
import { dLong } from "@/components/charts";
import { Audit, Merchant, Overview, Quality, Reviews, Worklist } from "./views";

const NAV = [
  { id: "overview", label: "Overview", icon: "M3 3h6v6H3zM11 3h6v4h-6zM11 9h6v8h-6zM3 11h6v6H3z" },
  { id: "worklist", label: "Worklist", icon: "M4 5h12M4 10h12M4 15h8" },
  { id: "reviews", label: "Lender reviews", icon: "M5 3h10v14l-5-3-5 3z" },
  { id: "quality", label: "Model quality", icon: "M3 16l4-5 3 3 6-8" },
  { id: "audit", label: "Audit log", icon: "M10 3a7 7 0 100 14 7 7 0 000-14zm0 3v4l3 2" },
] as const;

function useHash() {
  const [h, setH] = useState("overview");
  useEffect(() => {
    const read = () => setH(window.location.hash.replace(/^#/, "") || "overview");
    read(); window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);
  const go = useCallback((x: string) => { window.location.hash = x; window.scrollTo({ top: 0 }); }, []);
  return [h, go] as const;
}

export default function Console() {
  const [hash, go] = useHash();
  const [ov, setOv] = useState<any>(null);
  const [wl, setWl] = useState<any>(null);
  const [cases, setCases] = useState<any[]>([]);
  const [impact, setImpact] = useState<any>(null);
  const [ev, setEv] = useState<any>(null);
  const [trace, setTrace] = useState<any[]>([]);
  const [live, setLive] = useState<any>(null);
  const [offline, setOffline] = useState(false);
  const [tools, setTools] = useState(false);
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  const loadLive = () => Promise.all([get("/api/forecast"), get("/api/udhaar"), get("/api/merchant")]).then(([f, u, m]) => setLive({ f, u, activated: !!m?.profile?.activated })).catch(() => {});
  const loadCases = () => get("/api/console/cases").then((r) => setCases(r.cases)).catch(() => {});
  // Errors are swallowed: while the backend is down the banner shows, and everything reloads on reconnect.
  const load = () => {
    get("/api/console/overview").then(setOv).catch(() => {});
    get("/api/console/worklist").then(setWl).catch(() => {});
    get("/api/console/impact").then(setImpact).catch(() => {});
    get("/api/console/evals").then(setEv).catch(() => {});
    get("/api/console/trace?limit=120").then((r) => setTrace(r.events.filter((e: any) => e.type === "trace"))).catch(() => {});
    loadCases(); loadLive();
  };
  useEffect(() => { load(); }, []);   // eslint-disable-line react-hooks/exhaustive-deps
  useEvents((e) => {
    if (e.type === "connected") { setOffline(false); load(); }
    if (e.type === "disconnected") setOffline(true);
    if (e.type === "trace") setTrace((t) => [{ type: "trace", payload: e.payload, created_at: e.ts }, ...t].slice(0, 200));
    if (["payment_received", "forecast_updated", "links_sent", "demo_reset", "activated"].includes(e.type)) loadLive();
    if (["case_created", "case_decided", "demo_reset"].includes(e.type)) loadCases();
  });

  const view = hash.split("/")[0];
  const pending = cases.filter((c) => c.status === "pending").length;
  const p1 = wl ? wl.rows.filter((r: any) => r.priority === "P1").length : null;
  const title = view === "merchant" ? "Merchant" : NAV.find((n) => n.id === view)?.label ?? "Overview";
  const demo = (path: string) => post(path).then(() => { loadLive(); loadCases(); }).catch((e) => alert(e.message));

  return (
    <div className="flex min-h-screen bg-[#f6f8fa] text-ink">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-line bg-white md:flex">
        <div className="flex h-14 items-center gap-2 border-b border-line px-5"><Wordmark size={22} /><span className="text-sm font-semibold text-ink">Merchant Health</span></div>
        <nav className="flex-1 space-y-0.5 p-3">
          {NAV.map((n) => {
            const active = view === n.id || (n.id === "worklist" && view === "merchant");
            const badge = n.id === "worklist" ? p1 : n.id === "reviews" ? pending : null;
            return (
              <button key={n.id} onClick={() => go(n.id)} className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium ${active ? "bg-[#eef4ff] text-navy" : "text-[#3f4b5b] hover:bg-[#f6f8fa]"}`}>
                <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d={n.icon} /></svg>
                <span className="flex-1 text-left">{n.label}</span>
                {badge ? <span className={`rounded-md px-1.5 text-xs font-semibold tabular-nums ${n.id === "worklist" ? "bg-[#fbe9e9] text-[#9b1c1c]" : "bg-[#fff3df] text-[#7a4b00]"}`}>{badge}</span> : null}
              </button>
            );
          })}
        </nav>
        <div className="border-t border-line p-3">
          <button onClick={() => setTools(!tools)} className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-xs font-medium text-muted hover:bg-[#f6f8fa]">Presenter tools<span>{tools ? "−" : "+"}</span></button>
          {tools ? (
            <div className="mt-1 space-y-1 px-1">
              {[["Mark bank data 50 h old", "/api/demo/stale-bank?hours=50"], ["Refresh bank data (AA)", "/api/aa/refresh"], ["Soundbox: test ₹100", "/api/soundbox/test?amount=100"], ["Reset demo merchant", "/api/demo/reset"]].map(([l, p]) => (
                <button key={p} onClick={() => demo(p)} className="w-full rounded-md border border-line px-3 py-1.5 text-left text-xs text-ink hover:bg-[#f6f8fa]">{l}</button>
              ))}
            </div>
          ) : null}
          <div className="mt-2 flex items-center gap-2 px-3 py-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-navy text-xs font-semibold text-white">RO</span>
            <div className="text-xs"><div className="font-medium text-ink">Risk Ops</div><div className="text-muted">Mumbai West</div></div>
          </div>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        {offline ? <div className="bg-[#fef3f2] px-6 py-2 text-center text-sm font-medium text-[#b42318]">Can&apos;t reach the Munimji service on port 8000. Reconnecting…</div> : null}
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-3 border-b border-line bg-white/95 px-4 backdrop-blur md:px-6">
          <div className="flex items-center gap-3">
            <span className="md:hidden"><Wordmark size={20} /></span>
            <h1 className="text-[15px] font-semibold text-ink">{title}</h1>
            {ov ? <span className="hidden text-xs text-muted sm:inline">Mumbai book · data as of {dLong(ov.as_of)}</span> : null}
          </div>
          <span title="Sandbox: a synthetic book of 1,206 merchants calibrated to public Paytm, NPCI and RBI figures. Production connects to settlement data through the same MCP tools."
            className="inline-flex items-center gap-1.5 rounded-md border border-[#f6dcae] bg-[#fffaeb] px-2 py-1 text-xs font-medium text-[#7a4b00]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#f79009]" />Sandbox
          </span>
        </header>
        <nav className="flex gap-1 overflow-x-auto border-b border-line bg-white px-3 py-2 md:hidden">
          {NAV.map((n) => <button key={n.id} onClick={() => go(n.id)} className={`whitespace-nowrap rounded-md px-3 py-1.5 text-sm font-medium ${view === n.id ? "bg-[#eef4ff] text-navy" : "text-muted"}`}>{n.label}</button>)}
        </nav>

        <main className="mx-auto max-w-[1400px] p-4 md:p-6">
          {!mounted ? null : view === "overview" ? (ov ? <Overview ov={ov} live={live} go={go} /> : <Skeleton />)
            : view === "worklist" ? (wl ? <Worklist wl={wl} go={go} /> : <Skeleton />)
            : view === "merchant" ? <Merchant mid={hash.split("/")[1] || "M_RAHUL"} go={go} />
            : view === "reviews" ? <Reviews cases={cases} go={go} />
            : view === "quality" ? (impact ? <Quality impact={impact} ev={ev} /> : <Skeleton />)
            : view === "audit" ? <Audit trace={trace} /> : null}
        </main>
      </div>
    </div>
  );
}

function Skeleton() {
  return (
    <div className="animate-pulse space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-6">{Array.from({ length: 6 }).map((_, i) => <div key={i} className="h-24 rounded-xl bg-white" />)}</div>
      <div className="h-80 rounded-xl bg-white" />
    </div>
  );
}
