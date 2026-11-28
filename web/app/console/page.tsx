"use client";
import { useEffect, useState } from "react";
import { API, get, inr, post, useEvents, Wordmark } from "@/lib/api";

const DIAG: Record<string, { label: string; color: string; hint: string }> = {
  healthy: { label: "Healthy", color: "#12A150", hint: "No action" },
  seasonal: { label: "Seasonal dip", color: "#7FB8E0", hint: "No action: matches festival/season calendar" },
  device_issue: { label: "Soundbox issue", color: "#8E6CEF", hint: "Service ticket, not a risk flag" },
  qr_diversion: { label: "Payments moved to other QR", color: "#F5A524", hint: "Gentle nudge, not distress" },
  temporary_disruption: { label: "Temporary disruption", color: "#00BAF2", hint: "Merchant plan + inform lender" },
  genuine_decline: { label: "Genuine decline", color: "#E5484D", hint: "Evidence pack → human lender decision" },
  growth: { label: "Growing", color: "#0A3C86", hint: "Top-up / stock-up offer" },
};
const TABS = ["Overview", "Merchants", "Lender cases", "Impact & evidence", "Live agent trace"] as const;

function Bar({ v, max, color }: { v: number; max: number; color: string }) {
  return <div className="h-2.5 rounded-full bg-line"><div className="h-2.5 rounded-full" style={{ width: `${Math.min(100, (v / max) * 100)}%`, background: color }} /></div>;
}

function Spark({ series }: { series: any[] }) {
  if (!series?.length) return null;
  const w = 640, h = 170, max = Math.max(...series.map((s) => s.total_amt), 1);
  const x = (i: number) => (i * w) / (series.length - 1), y = (v: number) => h - 18 - (v / max) * (h - 30);
  const path = (k: string) => series.map((s, i) => `${i ? "L" : "M"}${x(i)},${y(s[k])}`).join(" ");
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full">
      <path d={path("total_amt")} fill="none" stroke="#002E6E" strokeWidth={2.5} />
      <path d={path("paytm_amt")} fill="none" stroke="#00BAF2" strokeWidth={2} />
      <path d={path("other_digital")} fill="none" stroke="#F5A524" strokeWidth={1.5} strokeDasharray="4 3" />
      {series.map((s, i) => (s.device_online === 0 ? <rect key={i} x={x(i) - 3} y={4} width={6} height={h - 22} fill="#8E6CEF" opacity={0.15} /> : null))}
      {series.map((s, i) => (s.edi_failed ? <circle key={"e" + i} cx={x(i)} cy={h - 8} r={3.5} fill="#E5484D" /> : null))}
      <text x={0} y={h - 1} fontSize={10} fill="#5B6B7F">{series[0].date}</text>
      <text x={w} y={h - 1} fontSize={10} fill="#5B6B7F" textAnchor="end">{series[series.length - 1].date}</text>
    </svg>
  );
}

export default function Console() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Overview");
  const [pf, setPf] = useState<any>(null);
  const [impact, setImpact] = useState<any>(null);
  const [cases, setCases] = useState<any[]>([]);
  const [sel, setSel] = useState<string>("M_RAJESH");
  const [detail, setDetail] = useState<any>(null);
  const [trace, setTrace] = useState<any[]>([]);
  const [credit, setCredit] = useState<any>(null);
  const [ev, setEv] = useState<any>(null);
  const [live, setLive] = useState<any>(null);
  const loadLive = () => Promise.all([get("/api/forecast"), get("/api/udhaar")]).then(([f, u]) => setLive({ f, u })).catch(() => {});

  const load = () => {
    get("/api/console/portfolio").then(setPf);
    get("/api/console/impact").then(setImpact);
    get("/api/console/evals").then(setEv).catch(() => {});
    get("/api/console/cases").then((r) => setCases(r.cases));
    get("/api/console/trace?limit=80").then((r) => setTrace(r.events.filter((e: any) => e.type === "trace")));
  };
  useEffect(load, []);
  useEffect(() => { loadLive(); }, []);
  useEffect(() => { get(`/api/console/merchant/${sel}`).then(setDetail).catch(() => setDetail(null)); }, [sel]);
  useEvents((e) => {
    if (e.type === "trace") setTrace((t) => [{ type: "trace", payload: e.payload, created_at: e.ts }, ...t].slice(0, 120));
    if (["payment_received", "forecast_updated", "links_sent", "demo_reset"].includes(e.type)) loadLive();
    if (["case_created", "case_decided", "demo_reset"].includes(e.type)) get("/api/console/cases").then((r) => setCases(r.cases));
  });

  const maxCount = pf ? Math.max(...pf.counts.map((c: any) => c.n)) : 1;
  const fact = (id: string) => impact?.facts?.find((f: any) => f.fact_id === id);

  return (
    <main className="min-h-screen">
      <header className="bg-navy px-6 py-4 text-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3"><Wordmark light size={26} /><span className="font-bold text-[#bfe9fb]">Munimji Console · Paytm Risk & Lending Partners</span></div>
          <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-bold">Synthetic, calibrated data · not Paytm production data</span>
        </div>
        <nav className="mx-auto mt-4 flex max-w-7xl gap-2 overflow-x-auto">
          {TABS.map((t) => (
            <button key={t} onClick={() => setTab(t)} className={`whitespace-nowrap rounded-full px-4 py-2 text-sm font-bold ${tab === t ? "bg-white text-navy" : "bg-white/10 text-white"}`}>{t}</button>
          ))}
        </nav>
      </header>

      <div className="mx-auto max-w-7xl p-4 sm:p-6">
        {tab === "Overview" && pf && (
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="card p-5 lg:col-span-2">
              <div className="text-sm font-bold text-muted">PORTFOLIO · {pf.total.toLocaleString("en-IN")} MUMBAI MERCHANTS (SIMULATED)</div>
              <div className="mt-1 text-2xl font-black text-ink">Same signal, different decision</div>
              <p className="text-sm text-muted">Munimji diagnoses <i>why</i> sales changed. {Math.round(pf.no_action_share * 100)}% need no action, so merchants aren&apos;t spammed.</p>
              <div className="mt-4 space-y-3">
                {pf.counts.map((c: any) => (
                  <div key={c.diagnosis}>
                    <div className="flex justify-between text-sm"><span className="font-bold">{DIAG[c.diagnosis].label}</span><span className="text-muted">{c.n} · {DIAG[c.diagnosis].hint}</span></div>
                    <Bar v={c.n} max={maxCount} color={DIAG[c.diagnosis].color} />
                  </div>
                ))}
              </div>
            </div>
            <div className="space-y-4">
              {[["paytm_soundbox", "Soundbox merchants"], ["paytm_fs_rev", "Fin. services revenue / qtr (₹ cr)"], ["paytm_dlg", "Default-loss-guarantee cost"], ["msme_formal_credit", "MSMEs with formal credit (%)"]].map(([id, l]) => {
                const f = fact(id);
                return f ? (
                  <a key={id} href={f.source_url} target="_blank" className="card block p-4">
                    <div className="text-xs font-bold text-muted">{l}</div>
                    <div className="text-xl font-black text-navy">{f.value} {f.unit.startsWith("crore") || f.unit.startsWith("%") ? f.unit.split(" ")[0] : ""}</div>
                    <div className="text-[11px] text-blue">{f.source_name} ↗</div>
                  </a>
                ) : null;
              })}
            </div>
            {live && (
              <div className="card p-5 lg:col-span-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="text-sm font-bold text-muted">LIVE TODAY · RAHUL GENERAL STORES (DEMO MERCHANT)</div>
                  <div className="flex gap-2">
                    <button onClick={() => post("/api/demo/stale-bank?hours=50").then(loadLive).catch((e) => alert(e.message))} className="rounded-lg bg-warn-bg px-3 py-1.5 text-xs font-bold text-[#9A6200]">Simulate stale bank data</button>
                    <button onClick={() => post("/api/aa/refresh").then(loadLive).catch((e) => alert(e.message))} className="rounded-lg bg-tint px-3 py-1.5 text-xs font-bold text-navy">Refresh bank</button>
                  </div>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-xl bg-bg p-3"><div className="text-xs text-muted">Next shortfall</div><div className={`text-2xl font-black ${live.f.shortfall ? "text-danger" : "text-success"}`}>{live.f.shortfall ? `${inr(live.f.shortfall.gap_p50)} · ${live.f.shortfall.weekday}` : "None ✓"}</div></div>
                  <div className="rounded-xl bg-bg p-3"><div className="text-xs text-muted">Udhaar collected via links</div><div className="text-2xl font-black text-success">{inr(live.u.entries.filter((x: any) => x.status === "paid").reduce((a: number, b: any) => a + b.amount, 0))}</div></div>
                  <div className="rounded-xl bg-bg p-3"><div className="text-xs text-muted">Udhaar still open</div><div className="text-2xl font-black text-navy">{inr(live.u.open_total)}</div></div>
                  <div className="rounded-xl bg-bg p-3"><div className="text-xs text-muted">Data Munimji sees</div><div className="text-2xl font-black text-navy">{Math.round(live.f.coverage.score * 100)}%{live.f.coverage.bank_stale_hours ? <span className="ml-2 text-sm text-[#9A6200]">bank {live.f.coverage.bank_stale_hours}h old</span> : null}</div></div>
                </div>
                <div className="mt-2 text-xs text-muted">Forecast: {live.f.model.split(" (")[0]} · loans {live.f.coverage.bank_stale_hours ? "paused (stale data)" : "only if policy allows"}</div>
              </div>
            )}
            <div className="card p-5 lg:col-span-3">
              <div className="text-sm font-bold text-muted">DEMO MERCHANTS</div>
              <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {pf.demo.map((m: any) => (
                  <button key={m.merchant_id} onClick={() => { setSel(m.merchant_id); setTab("Merchants"); }} className="rounded-xl border border-line p-4 text-left hover:border-blue">
                    <div className="flex items-center justify-between"><b>{m.shop_name}</b><span className="h-3 w-3 rounded-full" style={{ background: DIAG[m.diagnosis].color }} /></div>
                    <div className="text-xs text-muted">{m.area} · {m.category}</div>
                    <div className="mt-2 text-sm font-bold" style={{ color: DIAG[m.diagnosis].color }}>{DIAG[m.diagnosis].label}</div>
                    <div className="text-xs text-muted">{m.action_title}</div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "Merchants" && pf && (
          <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
            <div className="card max-h-[75vh] overflow-auto p-3">
              {[...pf.demo, ...pf.flagged_sample].map((m: any) => (
                <button key={m.merchant_id} onClick={() => setSel(m.merchant_id)} className={`mb-1 w-full rounded-lg p-3 text-left ${sel === m.merchant_id ? "bg-tint" : "hover:bg-bg"}`}>
                  <div className="flex items-center justify-between text-sm"><b className="truncate">{m.shop_name}</b><span className="ml-2 h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: DIAG[m.diagnosis].color }} /></div>
                  <div className="text-xs text-muted">{m.area} · {DIAG[m.diagnosis].label}</div>
                </button>
              ))}
            </div>
            {detail && (
              <div className="space-y-4">
                <div className="card p-5">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div><div className="text-2xl font-black">{detail.diagnosis.shop_name}</div><div className="text-sm text-muted">{detail.diagnosis.area} · {detail.diagnosis.category}</div></div>
                    <div className="rounded-xl px-4 py-2 text-right" style={{ background: DIAG[detail.diagnosis.diagnosis].color + "22" }}>
                      <div className="font-black" style={{ color: DIAG[detail.diagnosis.diagnosis].color }}>{DIAG[detail.diagnosis.diagnosis].label}</div>
                      <div className="text-xs text-muted">confidence {Math.round(detail.diagnosis.confidence * 100)}% · {detail.diagnosis.rule === "model" ? "LightGBM" : "rule"}</div>
                    </div>
                  </div>
                  <div className="mt-3 rounded-xl bg-tint p-3 text-sm text-navy"><b>Action:</b> {detail.diagnosis.action_title}{detail.diagnosis.rule !== "model" ? ` · Rule: ${detail.diagnosis.rule}` : ""}</div>
                  <div className="mt-4 text-sm font-bold text-muted">LAST 70 DAYS · <span className="text-navy">total</span> · <span className="text-blue">Paytm</span> · <span className="text-warn">other UPI/card</span> · <span style={{ color: "#8E6CEF" }}>Soundbox offline</span> · <span className="text-danger">● missed repayment</span></div>
                  <Spark series={detail.series} />
                </div>
                <div className="card p-5">
                  <div className="text-sm font-bold text-muted">WHY? TOP REASONS (SHAP)</div>
                  {detail.diagnosis.reasons.map((r: any) => (
                    <div key={r.feature} className="mt-3">
                      <div className="flex justify-between text-sm"><span className="font-bold">{r.label}</span><span className="text-muted">value {Math.abs(r.value) < 2 ? `${Math.round(r.value * 100)}%` : r.value} · impact {r.impact > 0 ? "+" : ""}{r.impact}</span></div>
                      <Bar v={Math.abs(r.impact)} max={Math.max(...detail.diagnosis.reasons.map((x: any) => Math.abs(x.impact)), 0.01)} color={r.impact > 0 ? "#002E6E" : "#9AA8B8"} />
                    </div>
                  ))}
                </div>
                {detail.diagnosis.merchant_id === "M_RAJESH" && (
                  <div className="card p-5">
                    <div className="text-sm font-bold text-muted">RESPONSIBLE LENDING CHECK</div>
                    <p className="mt-1 text-sm">Rajesh asks for a ₹1,00,000 loan. Would Munimji show it?</p>
                    <button onClick={() => post("/api/console/credit-check", { merchant_id: "M_RAJESH", amount: 100000 }).then(setCredit)} className="mt-3 rounded-xl bg-navy px-4 py-2 font-bold text-white">Run policy check</button>
                    {credit && credit.offers.map((o: any) => (
                      <div key={o.product_id} className={`mt-3 rounded-xl p-3 text-sm ${o.policy.allowed ? "bg-success-bg" : "bg-danger-bg"}`}>
                        <b>{o.policy.allowed ? "✓ Allowed" : "✕ Munimji says no"}</b> · {o.lender} · {o.product}
                        <ul className="mt-1 list-disc pl-5">{o.policy.reasons.map((r: string) => <li key={r}>{r}</li>)}</ul>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {tab === "Lender cases" && (
          <div className="space-y-4">
            {cases.map((c) => (
              <div key={c.id} className="card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div><div className="text-xs font-bold text-muted">CASE #{c.id} · {c.evidence?.merchant?.shop_name} · {c.evidence?.merchant?.area}</div><div className="text-xl font-black">{c.title}</div></div>
                  <span className={`rounded-full px-3 py-1 text-sm font-bold ${c.status === "pending" ? "bg-warn-bg text-[#9A6200]" : c.status === "approved" ? "bg-success-bg text-success" : "bg-danger-bg text-danger"}`}>{c.status}</span>
                </div>
                <div className="mt-4 grid gap-4 md:grid-cols-3">
                  <div><div className="text-xs font-bold text-muted">WHAT CHANGED</div>
                    {c.evidence?.what_changed && Object.entries(c.evidence.what_changed).slice(0, 6).map(([k, v]: any) => <div key={k} className="flex justify-between text-sm"><span>{k.replace(/_/g, " ")}</span><b>{Math.abs(v) < 2 ? `${Math.round(v * 100)}%` : v}</b></div>)}
                  </div>
                  <div><div className="text-xs font-bold text-muted">WHY (SHAP)</div>{c.evidence?.why?.map((r: any) => <div key={r.feature} className="text-sm">• {r.label}</div>)}<div className="mt-2 text-sm"><b>Recommended:</b> {c.evidence?.recommended}</div></div>
                  <div><div className="text-xs font-bold text-muted">WHAT MUNIMJI TRIED</div>{c.evidence?.interventions?.map((i: any, k: number) => <div key={k} className="text-sm">• {i.title} <span className="text-muted">({i.status})</span></div>)}
                    <div className="mt-2 text-xs text-danger">AI cannot: {c.evidence?.ai_cannot?.join(", ")}</div></div>
                </div>
                {c.status === "pending" && (
                  <div className="mt-4 flex gap-2">
                    <button onClick={() => post(`/api/console/cases/${c.id}/decision`, { decision: "approve", note: "30-day reduced EDI plan approved" })} className="rounded-xl bg-success px-4 py-2 font-bold text-white">Approve repayment plan</button>
                    <button onClick={() => post(`/api/console/cases/${c.id}/decision`, { decision: "reject" })} className="rounded-xl bg-line px-4 py-2 font-bold">Reject</button>
                  </div>
                )}
                {c.decision && <div className="mt-3 text-sm text-muted">Human decision: {c.decision}</div>}
              </div>
            ))}
          </div>
        )}

        {tab === "Impact & evidence" && impact && (
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="card p-5">
              <div className="text-xs font-bold text-muted">SIMULATED A/B · {impact.impact_sim.n_per_arm} MERCHANTS PER ARM</div>
              <div className="mt-3 text-sm">Missed repayment when a cash gap hits</div>
              <div className="mt-1 flex items-end gap-6">
                <div><div className="text-3xl font-black text-danger">{impact.impact_sim.control_missed_repayment_pct}%</div><div className="text-xs text-muted">without Munimji</div></div>
                <div><div className="text-3xl font-black text-success">{impact.impact_sim.munimji_missed_repayment_pct}%</div><div className="text-xs text-muted">with Munimji</div></div>
              </div>
              <div className="mt-3 text-sm">Gaps closed with no new loan: <b>{impact.impact_sim.gaps_closed_without_new_loan_pct}%</b></div>
              <div className="text-sm">Udhaar recovered / merchant: <b>{inr(impact.impact_sim.udhaar_recovered_inr_per_merchant)}</b></div>
              <div className="mt-3 rounded-lg bg-warn-bg p-2 text-[11px] text-[#9A6200]">{impact.impact_sim.label}. Assumptions: {Object.entries(impact.impact_sim.assumptions).map(([k, v]) => `${k}=${v}`).join(", ")}</div>
            </div>
            <div className="card p-5">
              <div className="text-xs font-bold text-muted">FORECAST BACKTEST · 14-DAY ERROR (MAPE, lower is better)</div>
              {[["Chronos-2 + covariates", impact.forecast_backtest.mean.chronos2_covariates, "#12A150"], ["Chronos-2, no covariates", impact.forecast_backtest.mean.chronos2_no_covariates, "#00BAF2"], ["Seasonal naive baseline", impact.forecast_backtest.mean.seasonal_naive, "#E5484D"]].map(([l, v, c]: any) => (
                <div key={l} className="mt-3"><div className="flex justify-between text-sm"><span>{l}</span><b>{v}%</b></div><Bar v={v} max={45} color={c} /></div>
              ))}
              <div className="mt-3 text-xs text-muted">P10–P90 band contains the actual {impact.forecast_backtest.mean.p10_p90_coverage}% of days. 9 windows × 3 shops.</div>
            </div>
            <div className="card p-5">
              <div className="text-xs font-bold text-muted">DIAGNOSIS MODEL · 300 HELD-OUT MERCHANTS</div>
              <div className="mt-3 flex justify-between text-sm"><span>Rules + LightGBM (shipped)</span><b>{Math.round(impact.diagnosis_metrics.rules_plus_lightgbm_accuracy * 100)}%</b></div>
              <Bar v={impact.diagnosis_metrics.rules_plus_lightgbm_accuracy} max={1} color="#12A150" />
              <div className="mt-3 flex justify-between text-sm"><span>Decision tree (depth 4)</span><b>{Math.round(impact.diagnosis_metrics.decision_tree_depth4_accuracy * 100)}%</b></div>
              <Bar v={impact.diagnosis_metrics.decision_tree_depth4_accuracy} max={1} color="#F5A524" />
              <div className="mt-3 text-xs text-muted">Every diagnosis ships with SHAP reasons. 7 classes.</div>
              <div className="mt-4 rounded-lg bg-tint p-3 text-xs text-navy">MCP server: <code suppressHydrationWarning>{API}/mcp/</code> · 15 tools · Bearer token · try it in MCP Inspector</div>
            </div>
            {ev?.report && (
              <div className="card p-5 lg:col-span-3">
                <div className="text-xs font-bold text-muted">VOICE ANSWER EVALS · {ev.report.cases} CASES (HINDI · MARATHI · HINGLISH · ENGLISH · ATTACKS) · {ev.report.ran_at}</div>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                  {[["Intent", ev.report.intent_accuracy + "%"], ["Correct numbers", ev.report.numeric_correctness + "%"], ["No invented ₹", ev.report.faithfulness + "%"],
                    ["Language match", ev.report.language_match + "%"], ["Attacks blocked", `${ev.report.guard_blocked}/${ev.report.guard_cases}`],
                    ["Deterministic p50", `${ev.report.latency_ms_rules_p50} ms`]].map(([l, v]) => (
                    <div key={l} className="rounded-xl bg-tint p-3"><div className="text-xs text-muted">{l}</div><div className="text-2xl font-black text-navy">{v}</div></div>
                  ))}
                </div>
                <div className="mt-3 max-h-64 overflow-auto text-xs">
                  {ev.rows.map((r: any) => (
                    <div key={r.id} className="flex gap-2 border-b border-line py-1">
                      <span className={`w-10 font-bold ${r.intent_ok && r.correct && r.faithful && r.lang_ok ? "text-success" : "text-danger"}`}>{r.intent_ok && r.correct && r.faithful && r.lang_ok ? "PASS" : "FAIL"}</span>
                      <span className="w-14 text-muted">{r.route}</span><span className="w-14 text-muted">{r.ms} ms</span>
                      <span className="w-64 truncate">{r.text}</span><span className="flex-1 truncate text-muted">{r.reply}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            <div className="card p-5 lg:col-span-3">
              <div className="text-xs font-bold text-muted">WHY THIS MATTERS · SOURCES</div>
              <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {impact.facts.map((f: any) => (
                  <a key={f.fact_id} href={f.source_url} target="_blank" className="rounded-lg border border-line p-3 text-sm hover:border-blue">
                    <div className="font-bold">{f.statistic}</div><div className="text-navy">{f.value} {f.unit}</div><div className="text-[11px] text-blue">{f.source_name} · {f.as_of_date} ↗</div>
                  </a>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === "Live agent trace" && (
          <div className="card p-5">
            <div className="text-sm font-bold text-muted">EVERY TOOL CALL MUNIMJI MAKES (MCP / LangGraph / OCR / voice), LIVE</div>
            <div className="mt-3 divide-y divide-line">
              {trace.map((t, i) => (
                <div key={i} className="flex flex-wrap items-center gap-3 py-2 font-mono text-sm">
                  <span className="text-muted">{String(t.created_at).slice(11, 19)}</span>
                  <span className={`rounded px-2 py-0.5 text-xs font-bold ${t.payload.via === "mcp" ? "bg-navy text-white" : t.payload.via === "langgraph" ? "bg-blue text-white" : "bg-line"}`}>{t.payload.via}</span>
                  <b>{t.payload.step}</b>
                  {t.payload.ms !== null && t.payload.ms !== undefined && <span className="text-muted">{t.payload.ms} ms</span>}
                  <span className="truncate text-muted">{JSON.stringify(t.payload.detail)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
