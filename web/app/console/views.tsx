"use client";
import { useEffect, useMemo, useState } from "react";
import { API, get, post } from "@/lib/api";
import { BarList, ColumnChart, dLong, dShort, inrCompact, inrFull, Legend, LineChart, rolling, SERIES, Sparkline, STATUS } from "@/components/charts";
import { Chip, DIAG, Diag, DiagBadge, Panel, pct, Priority, Stat, StatusIcon, titleCase } from "./ui";

const CHANNELS = [
  { key: "paytm", label: "Paytm QR & Soundbox", color: SERIES.paytm },
  { key: "other_digital", label: "Other UPI & cards", color: SERIES.other },
  { key: "cash", label: "Cash (estimated)", color: SERIES.cash },
];
const FESTIVALS = [
  { date: "2026-09-14", label: "Ganesh Chaturthi" }, { date: "2026-10-20", label: "Dussehra" }, { date: "2026-11-08", label: "Diwali" },
];

/* =============================== OVERVIEW =============================== */
function Smooth({ on, set }: { on: boolean; set: (v: boolean) => void }) {
  return (
    <div className="inline-flex rounded-lg border border-line p-0.5 text-xs font-medium">
      {[["7-day average", true], ["Daily", false]].map(([l, v]) => (
        <button key={String(l)} onClick={() => set(v as boolean)} className={`rounded-md px-2.5 py-1 ${on === v ? "bg-[#eef2f6] text-ink" : "text-muted"}`}>{l as string}</button>
      ))}
    </div>
  );
}

export function Overview({ ov, live, go }: { ov: any; live: any; go: (h: string) => void }) {
  const [smooth, setSmooth] = useState(true);
  const series = (smooth ? rolling(ov.series, ["paytm", "other_digital", "cash"]) : ov.series).slice(-90);
  const markers = FESTIVALS.map((f) => ({ ...f, color: "#9aa5b4" }));
  const gmvDelta = ov.gmv_30d_prev ? ov.gmv_30d / ov.gmv_30d_prev - 1 : null;
  const action = ov.diagnoses.filter((d: any) => d.action !== "none");
  const cleared = ov.diagnoses.filter((d: any) => d.action === "none");
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Stat label="Merchants monitored" value={ov.merchants.toLocaleString("en-IN")} sub={<>{Math.round((ov.auto_cleared / ov.merchants) * 100)}% need no action</>} />
        <Stat label="Sales, last 30 days" value={inrCompact(ov.gmv_30d)} delta={gmvDelta !== null ? { v: gmvDelta, goodWhenUp: true } : null} sub="vs previous 30" />
        <Stat label="Paytm share of sales" value={`${(ov.paytm_share_30d * 100).toFixed(1)}%`} sub="of sales across all channels" />
        <Stat label="Loan book outstanding" value={inrCompact(ov.loan_book.outstanding)} sub={`${ov.loan_book.loans} active loans`} />
        <Stat label="Exposure at risk" value={inrCompact(ov.at_risk.outstanding)} tone="critical" sub={`${ov.at_risk.loans} loans · ${((ov.at_risk.outstanding / Math.max(ov.loan_book.outstanding, 1)) * 100).toFixed(1)}% of book`} />
        <Stat label="Borrowers missing EDI" value={ov.missed_repayment_merchants_30d} sub={`of ${ov.loan_book.loans}, last 30 days`} />
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Panel className="xl:col-span-2" title="Daily sales across the book, by channel" subtitle={`Last 90 days to ${dLong(ov.as_of)} · dashed lines mark festivals`} right={<Smooth on={smooth} set={setSmooth} />}>
          <div className="mb-2"><Legend series={CHANNELS} /></div>
          <LineChart data={series} series={CHANNELS} markers={markers} height={330} />
        </Panel>
        <Panel title="Triage result" subtitle="Why each merchant's sales moved, and what happens next">
          <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Needs action · {action.reduce((a: number, b: any) => a + b.n, 0)}</div>
          <BarList rows={action.map((d: any) => ({ key: d.diagnosis, label: DIAG[d.diagnosis as Diag].label, value: d.n, color: STATUS[DIAG[d.diagnosis as Diag].tone],
            icon: <StatusIcon tone={DIAG[d.diagnosis as Diag].tone} />, note: d.exposure ? `${inrCompact(d.exposure)} lent` : undefined }))} />
          <div className="mb-2 mt-5 text-xs font-semibold uppercase tracking-wide text-muted">No action needed · {cleared.reduce((a: number, b: any) => a + b.n, 0)}</div>
          <BarList rows={cleared.map((d: any) => ({ key: d.diagnosis, label: DIAG[d.diagnosis as Diag].label, value: d.n, color: "#b8c2ce", icon: <StatusIcon tone={DIAG[d.diagnosis as Diag].tone} /> }))} />
          <button onClick={() => go("worklist")} className="mt-5 w-full rounded-lg border border-line py-2 text-sm font-medium text-ink hover:bg-[#f6f8fa]">Open worklist →</button>
        </Panel>
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Panel className="xl:col-span-2" title="Missed repayments per day" subtitle="Borrowers whose daily repayment (EDI) failed from settlements">
          <ColumnChart data={ov.series.slice(-90)} valueKey="missed_edi" label="Missed repayments" color="#5b6b7f" />
        </Panel>
        <Panel title="Munimji pilot merchants" subtitle="Live cash position of merchants using the Soundbox CFO" right={<span className="inline-flex items-center gap-1.5 rounded-md bg-[#ecfdf3] px-2 py-0.5 text-xs font-semibold text-[#067647]"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#12b76a]" />Live</span>}>
          {live ? <LiveMerchant live={live} go={go} /> : <div className="text-sm text-muted">Loading…</div>}
        </Panel>
      </div>
    </div>
  );
}

function LiveMerchant({ live, go }: { live: any; go: (h: string) => void }) {
  const sf = live.f.shortfall, stale = live.f.coverage.bank_stale_hours;
  const collected = live.u.entries.filter((x: any) => x.status === "paid").reduce((a: number, b: any) => a + b.amount, 0);
  return (
    <button onClick={() => go("merchant/M_RAHUL")} className="w-full text-left">
      <div className="flex items-center justify-between gap-2"><div><div className="font-semibold text-ink">Rahul General Stores</div><div className="text-xs text-muted">Rahul Sharma · Borivali West · Kirana</div></div>
        <span className={`rounded-md px-2 py-0.5 text-xs font-medium ${live.activated ? "bg-[#eef4ff] text-navy" : "bg-[#eef2f6] text-muted"}`}>{live.activated ? "Activated" : "Invited"}</span></div>
      <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-lg bg-[#f6f8fa] p-3"><dt className="text-xs text-muted">Next cash gap</dt>
          <dd className={`mt-0.5 text-lg font-semibold tabular-nums ${sf ? "text-[#b42318]" : "text-[#067647]"}`}>{live.f.locked ? "—" : sf ? `${inrFull(sf.gap_p50)}` : "None"}</dd>
          <dd className="text-xs text-muted">{live.f.locked ? "not activated yet" : sf ? `${sf.weekday} ${dShort(sf.date)} · ${Math.round(sf.probability * 100)}% likely` : "next 14 days"}</dd></div>
        <div className="rounded-lg bg-[#f6f8fa] p-3"><dt className="text-xs text-muted">Credit collected via links</dt>
          <dd className="mt-0.5 text-lg font-semibold tabular-nums text-ink">{inrFull(collected)}</dd><dd className="text-xs text-muted">{inrFull(live.u.open_total)} still open</dd></div>
        <div className="rounded-lg bg-[#f6f8fa] p-3"><dt className="text-xs text-muted">Money visible to Munimji</dt>
          <dd className="mt-0.5 text-lg font-semibold tabular-nums text-ink">{Math.round(live.f.coverage.score * 100)}%</dd><dd className="text-xs text-muted">{live.f.coverage.score > 0.5 ? "Paytm + bank (AA)" : "Paytm only"}</dd></div>
        <div className="rounded-lg bg-[#f6f8fa] p-3"><dt className="text-xs text-muted">Bank data</dt>
          <dd className={`mt-0.5 text-lg font-semibold ${stale ? "text-[#b54708]" : "text-ink"}`}>{stale ? `${stale} h old` : live.f.coverage.score > 0.5 ? "Fresh" : "Not linked"}</dd>
          <dd className="text-xs text-muted">{stale ? "loan offers paused" : "loan offers by policy"}</dd></div>
      </dl>
    </button>
  );
}

/* =============================== WORKLIST =============================== */
const QUEUES = ["Lender review", "Cash-flow plan", "Device service", "QR re-engagement", "Credit offer"];
export function Worklist({ wl, go }: { wl: any; go: (h: string) => void }) {
  const [queue, setQueue] = useState<string | null>(null);
  const [pri, setPri] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [limit, setLimit] = useState(40);
  const rows = useMemo(() => wl.rows.filter((r: any) => (!queue || r.queue === queue) && (!pri || r.priority === pri) &&
    (!q || `${r.shop_name} ${r.owner} ${r.area} ${r.merchant_id}`.toLowerCase().includes(q.toLowerCase()))), [wl, queue, pri, q]);
  const count = (f: (r: any) => boolean) => wl.rows.filter(f).length;
  return (
    <Panel pad={false}>
      <div className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3">
        <Chip active={!queue} onClick={() => setQueue(null)} count={wl.rows.length}>All queues</Chip>
        {QUEUES.map((x) => <Chip key={x} active={queue === x} onClick={() => setQueue(queue === x ? null : x)} count={count((r) => r.queue === x)}>{x}</Chip>)}
        <div className="ml-auto flex items-center gap-2">
          {["P1", "P2", "P3"].map((p) => <Chip key={p} active={pri === p} onClick={() => setPri(pri === p ? null : p)} count={count((r) => r.priority === p)}>{p}</Chip>)}
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search merchant, owner, area" className="h-9 w-56 rounded-lg border border-line px-3 text-sm outline-none focus:border-navy" />
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[1040px] text-sm">
          <thead className="bg-[#f8fafc] text-left text-xs font-medium text-muted">
            <tr>{["", "Merchant", "Diagnosis", "Sales, 28 days", "Missed EDI", "Loan outstanding", "Next step", ""].map((h, i) => <th key={i} className="whitespace-nowrap px-4 py-2.5 font-medium">{h}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.slice(0, limit).map((r: any) => (
              <tr key={r.merchant_id} onClick={() => go(`merchant/${r.merchant_id}`)} className="cursor-pointer hover:bg-[#f8fafc]">
                <td className="px-4 py-3"><Priority p={r.priority} /></td>
                <td className="min-w-[230px] px-4 py-3"><div className="font-medium text-ink">{r.shop_name}</div><div className="text-xs text-muted">{r.owner} · {r.area} · {titleCase(r.category)}</div></td>
                <td className="px-3 py-3"><DiagBadge d={r.diagnosis} conf={r.confidence} /><div className="mt-0.5 max-w-52 truncate text-xs text-muted" title={r.top_reason}>{r.top_reason}</div></td>
                
                <td className="px-4 py-3"><div className="flex items-center gap-2"><Sparkline values={r.spark} /><span className={`tabular-nums text-xs ${r.sales_change_28d < -0.15 ? "text-[#b42318]" : "text-muted"}`}>{pct(r.sales_change_28d)}</span></div></td>
                <td className="px-4 py-3 tabular-nums">{r.outstanding ? (r.missed_edi_28d ? <span className="whitespace-nowrap font-medium text-[#b42318]">{r.missed_edi_28d} {r.missed_edi_28d === 1 ? "day" : "days"}</span> : "0") : <span className="text-muted">—</span>}</td>
                <td className="whitespace-nowrap px-4 py-3">{r.outstanding ? <><div className="tabular-nums text-ink">{inrFull(r.outstanding)}</div><div className="text-xs text-muted">{r.lender}{r.loan_status === "overdue" ? <span className="font-medium text-[#b42318]"> · overdue</span> : ""}</div></> : <span className="text-muted">No loan</span>}</td>
                <td className="whitespace-nowrap px-4 py-3"><div className="text-ink">{r.queue}</div><div className="text-xs text-muted">{r.team}</div></td>
                <td className="px-4 py-3 text-right text-muted">›</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between border-t border-line px-4 py-3 text-xs text-muted">
        <span>Showing {Math.min(limit, rows.length)} of {rows.length} · sorted by priority, then exposure</span>
        {rows.length > limit ? <button onClick={() => setLimit(limit + 40)} className="rounded-lg border border-line px-3 py-1.5 font-medium text-ink hover:bg-[#f6f8fa]">Show more</button> : null}
      </div>
    </Panel>
  );
}

/* =============================== MERCHANT 360 =============================== */
function mid10(id: string) {   // display-only merchant number, stable per merchant
  let h = 2166136261;
  for (const c of id) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  return `PYTM${String(h).padStart(10, "0").slice(0, 10)}`;
}
export function Merchant({ mid, go }: { mid: string; go: (h: string) => void }) {
  const [m, setM] = useState<any>(null);
  const [amount, setAmount] = useState(100000);
  const [credit, setCredit] = useState<any>(null);
  const [smooth, setSmooth] = useState(true);
  useEffect(() => { setM(null); setCredit(null); get(`/api/console/merchant/${mid}`).then(setM).catch(() => setM({ error: true })); }, [mid]);
  if (!m) return <div className="p-8 text-sm text-muted">Loading merchant…</div>;
  if (m.error) return <div className="p-8 text-sm text-muted">Merchant not found.</div>;
  const p = m.profile, d = m.diagnosis, s = m.series;
  const last30 = s.slice(-30), prev28 = s.slice(-56, -28), last28 = s.slice(-28);
  const sum = (a: any[], k: string) => a.reduce((x, y) => x + (y[k] || 0), 0);
  const avg = sum(last30, "total_amt") / Math.max(last30.length, 1);
  const chg = sum(prev28, "total_amt") ? sum(last28, "total_amt") / sum(prev28, "total_amt") - 1 : null;
  const share = sum(last30, "paytm_amt") / Math.max(sum(last30, "total_amt"), 1);
  const offline = s.filter((x: any) => x.device_online === 0);
  const maxImpact = Math.max(...d.reasons.map((r: any) => Math.abs(r.impact)), 0.01);
  const chartData = smooth ? rolling(s, ["paytm_amt", "other_digital", "cash_amt"]) : s;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <button onClick={() => go("worklist")} className="mb-1 text-xs font-medium text-muted hover:text-ink">← Worklist</button>
          <h1 className="text-xl font-semibold text-ink">{p.shop_name}</h1>
          <div className="mt-0.5 text-sm text-muted">{p.owner} · {p.area}, {p.city} · {titleCase(p.category)} · on Paytm {Math.floor(p.vintage_months / 12)} yr {p.vintage_months % 12} mo · MID {mid10(p.merchant_id)}</div>
        </div>
        <div className="flex items-center gap-2">{m.queue ? <><Priority p={m.queue.priority} /><span className="text-sm text-ink">{m.queue.name}</span><span className="text-xs text-muted">· {m.queue.team}</span></> : <span className="text-sm text-muted">No action needed</span>}</div>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        <Stat label="Average daily sales" value={inrFull(avg)} sub="last 30 days" />
        <Stat label="Sales vs previous 28 days" value={pct(chg, 1)} tone={chg !== null && chg < -0.15 ? "critical" : undefined} />
        <Stat label="Paytm share" value={`${(share * 100).toFixed(0)}%`} sub="of all channels" />
        <Stat label="Loan outstanding" value={m.loan ? inrFull(m.loan.outstanding) : "No loan"} sub={m.loan ? `${m.loan.lender} · EDI ${inrFull(m.loan.daily_edi)}` : undefined} />
        <Stat label="Missed repayments" value={m.loan ? `${m.missed_edi_30d} days` : "—"} tone={m.missed_edi_30d >= 3 ? "critical" : undefined} sub="last 30 days" />
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Panel className="xl:col-span-2" title="Daily sales by channel" subtitle={`Last 90 days${offline.length ? ` · Soundbox offline on ${offline.length} days (amber lines)` : ""}`} right={<Smooth on={smooth} set={setSmooth} />}>
          <div className="mb-2"><Legend series={CHANNELS} /></div>
          <LineChart data={chartData} series={CHANNELS.map((c) => ({ ...c, key: c.key === "paytm" ? "paytm_amt" : c.key === "cash" ? "cash_amt" : c.key }))}
            markers={[...FESTIVALS.map((f) => ({ ...f, color: "#c3cad4" })), ...offline.map((o: any) => ({ date: o.date, label: "Soundbox offline", color: STATUS.warning }))]} height={250} />
          {m.loan ? (
            <div className="mt-4">
              <div className="mb-1 text-xs font-medium text-muted">Repayment status per day · red = EDI not collected from settlement</div>
              <div className="flex h-3 gap-px overflow-hidden rounded">{s.map((x: any) => <div key={x.date} title={`${dLong(x.date)}: ${x.edi_failed ? "missed" : "paid"}`} className="flex-1" style={{ background: x.edi_failed ? STATUS.critical : "#d5dce4" }} />)}</div>
            </div>
          ) : null}
        </Panel>
        <Panel title="Diagnosis" subtitle={`${d.rule === "model" ? "LightGBM classifier" : "Policy rule"} · explained with SHAP`}>
          <DiagBadge d={d.diagnosis} conf={d.confidence} />
          <div className="mt-4 text-xs font-semibold uppercase tracking-wide text-muted">Strongest signals</div>
          <div className="mt-2 space-y-3">
            {d.reasons.map((r: any) => (
              <div key={r.feature}>
                <div className="flex justify-between gap-2 text-sm"><span className="text-ink">{r.label}</span><span className="tabular-nums text-muted">{Math.abs(r.value) < 2 ? pct(r.value) : r.value}</span></div>
                <div className="mt-1 h-1.5 rounded-full bg-[#eef2f6]"><div className="h-1.5 rounded-full bg-navy" style={{ width: `${(Math.abs(r.impact) / maxImpact) * 100}%` }} /></div>
              </div>
            ))}
          </div>
          <div className="mt-5 rounded-lg bg-[#f6f8fa] p-3 text-sm"><div className="text-xs text-muted">Recommended next step</div><div className="mt-0.5 font-medium text-ink">{d.action_title}</div></div>
        </Panel>
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <Panel title="Munimji activity" subtitle="Actions the merchant approved, and payments that followed">
          {m.actions.length || m.payment_links.length ? (
            <ul className="divide-y divide-line text-sm">
              {m.actions.map((a: any, i: number) => <li key={"a" + i} className="flex justify-between gap-3 py-2"><span className="text-ink">{a.title}</span><span className="text-xs text-muted">{a.status} · {String(a.created_at).slice(11, 16)}</span></li>)}
              {m.payment_links.map((l: any, i: number) => <li key={"l" + i} className="flex justify-between gap-3 py-2"><span className="text-ink">Payment link · {l.customer} · {inrFull(l.amount)}</span><span className={`text-xs ${l.status === "paid" ? "font-medium text-[#067647]" : "text-muted"}`}>{l.status}</span></li>)}
            </ul>
          ) : <p className="text-sm text-muted">Merchant has not activated Munimji. Diagnosis runs on Paytm settlement data only.</p>}
        </Panel>
        <Panel title="Responsible-lending check" subtitle="Would a new loan be shown to this merchant? Rules R4–R7">
          <div className="flex flex-wrap items-end gap-2">
            <label className="text-xs text-muted">Requested amount<input type="number" value={amount} step={5000} onChange={(e) => setAmount(+e.target.value)} className="mt-1 block h-9 w-40 rounded-lg border border-line px-3 text-sm text-ink outline-none focus:border-navy" /></label>
            <button onClick={() => post("/api/console/credit-check", { merchant_id: mid, amount }).then(setCredit)} className="h-9 rounded-lg bg-navy px-4 text-sm font-medium text-white">Run check</button>
          </div>
          {credit ? (
            <div className="mt-4 space-y-2">
              {credit.offers.map((o: any) => (
                <div key={o.product_id} className="rounded-lg border border-line p-3 text-sm">
                  <div className="flex items-center gap-2 font-medium text-ink"><StatusIcon tone={o.policy.allowed ? "good" : "critical"} />{o.policy.allowed ? "Can be offered" : "Blocked"} · {o.product}</div>
                  <div className="text-xs text-muted">{String(o.lender).split(" (")[0]}</div>
                  <ul className="mt-1.5 list-disc space-y-0.5 pl-5 text-xs text-muted">{o.policy.reasons.map((r: string) => <li key={r}>{r}</li>)}</ul>
                </div>
              ))}
            </div>
          ) : null}
        </Panel>
      </div>
    </div>
  );
}

/* =============================== LENDER REVIEWS =============================== */
export function Reviews({ cases, go }: { cases: any[]; go: (h: string) => void }) {
  if (!cases.length) return <Panel><p className="text-sm text-muted">No cases waiting for a lender decision.</p></Panel>;
  return (
    <div className="space-y-5">
      {cases.map((c) => {
        const ev = c.evidence || {}, sales = (ev.sales_56d || []).map((x: any) => ({ ...x, date: String(x.date).slice(0, 10) }));
        return (
          <Panel key={c.id} title={<span>Case #{c.id} · {ev.merchant?.shop_name}</span>} subtitle={`${ev.merchant?.area ?? ""} · opened ${String(c.created_at).slice(0, 16).replace("T", " ")} · ${c.title}`}
            right={<span className={`rounded-md px-2 py-0.5 text-xs font-semibold ${c.status === "pending" ? "bg-[#fff3df] text-[#7a4b00]" : c.status === "approved" ? "bg-[#ecfdf3] text-[#067647]" : "bg-[#fbe9e9] text-[#9b1c1c]"}`}>{titleCase(c.status === "pending" ? "awaiting decision" : c.status)}</span>}>
            <div className="grid gap-5 lg:grid-cols-3">
              <div className="lg:col-span-2">
                <div className="mb-1 flex items-center justify-between"><div className="text-xs font-medium text-muted">Sales, last 56 days</div><Legend series={[{ key: "total", label: "Daily sales", color: "#b8c2ce" }, { key: "avg", label: "7-day average", color: SERIES.paytm }]} /></div>
                <LineChart data={rolling(sales, ["total"]).map((r: any, i: number) => ({ ...r, avg: r.total, total: sales[i].total }))} series={[{ key: "total", label: "Daily sales", color: "#b8c2ce" }, { key: "avg", label: "7-day average", color: SERIES.paytm }]} height={200} />
                <div className="mb-1 mt-3 text-xs font-medium text-muted">Repayment per day · red = EDI not collected</div>
                <div className="flex h-2.5 gap-px overflow-hidden rounded">{sales.map((x: any) => <div key={x.date} title={`${dLong(x.date)}: ${x.edi_failed ? "missed" : "paid"}`} className="flex-1" style={{ background: x.edi_failed ? STATUS.critical : "#d5dce4" }} />)}</div>
              </div>
              <div className="space-y-4 text-sm">
                <div><div className="text-xs font-semibold uppercase tracking-wide text-muted">Evidence</div>
                  {ev.why?.map((r: any) => <div key={r.feature} className="mt-1 flex justify-between gap-2"><span className="text-ink">{r.label}</span><span className="tabular-nums text-muted">{Math.abs(r.value) < 2 ? pct(r.value) : r.value}</span></div>)}</div>
                <div><div className="text-xs font-semibold uppercase tracking-wide text-muted">Already tried by Munimji</div>
                  {ev.interventions?.length ? ev.interventions.map((i: any, k: number) => <div key={k} className="mt-1 text-ink">{i.title} <span className="text-muted">· {String(i.status).replace(/_/g, " ")}</span></div>) : <div className="mt-1 text-muted">Nothing yet</div>}</div>
                <div className="rounded-lg bg-[#f6f8fa] p-3 text-xs text-muted">Munimji does not: {ev.ai_cannot?.join(", ")}. A credit officer decides.</div>
              </div>
            </div>
            <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-line pt-4">
              {c.status === "pending" ? (
                <>
                  <button onClick={() => post(`/api/console/cases/${c.id}/decision`, { decision: "approve", note: "30-day reduced EDI plan approved" })} className="h-9 rounded-lg bg-navy px-4 text-sm font-medium text-white">Approve 30-day reduced EDI</button>
                  <button onClick={() => post(`/api/console/cases/${c.id}/decision`, { decision: "reject" })} className="h-9 rounded-lg border border-line px-4 text-sm font-medium text-ink">Decline</button>
                </>
              ) : <span className="text-sm text-muted">Decision: <b className="text-ink">{c.decision}</b>{c.decided_at ? ` · ${String(c.decided_at).slice(0, 16)}` : ""}</span>}
              <button onClick={() => go(`merchant/${c.merchant_id}`)} className="ml-auto text-sm font-medium text-[#175cd3]">Open merchant →</button>
            </div>
          </Panel>
        );
      })}
    </div>
  );
}

/* =============================== MODEL QUALITY =============================== */
export function Quality({ impact, ev }: { impact: any; ev: any }) {
  const bt = impact.forecast_backtest.mean, dm = impact.diagnosis_metrics, sim = impact.impact_sim;
  return (
    <div className="space-y-5">
      <div className="grid gap-5 xl:grid-cols-3">
        <Panel title="Cash forecast accuracy" subtitle="14-day backtest, 9 cut-off dates × 3 merchants · error (MAPE), lower is better">
          <BarList format={(n) => `${n}%`} rows={[
            { key: "c", label: "Chronos-2 with festival, salary & rain signals", value: bt.chronos2_covariates, color: "#175cd3", note: "in production" },
            { key: "n", label: "Chronos-2, sales history only", value: bt.chronos2_no_covariates, color: "#9aa5b4" },
            { key: "s", label: "Same day last week (baseline)", value: bt.seasonal_naive, color: "#c3cad4" },
          ]} />
          <p className="mt-4 text-xs text-muted">The P10–P90 range contained the actual value on {bt.p10_p90_coverage}% of days (target 80%).</p>
        </Panel>
        <Panel title="Sales-change diagnosis" subtitle={`${dm.test_size} held-out merchants · ${dm.classes.length} classes`}>
          <BarList format={(n) => `${Math.round(n * 100)}%`} rows={[
            { key: "l", label: "Rules + LightGBM", value: dm.rules_plus_lightgbm_accuracy, color: "#175cd3", note: "in production" },
            { key: "t", label: "Decision tree (depth 4)", value: dm.decision_tree_depth4_accuracy, color: "#c3cad4" },
          ]} />
          <p className="mt-4 text-xs text-muted">Each diagnosis ships with its top SHAP reasons so an analyst can see why.</p>
        </Panel>
        <Panel title="Projected impact" subtitle={`Simulation · ${sim.n_per_arm.toLocaleString("en-IN")} merchants per arm, assumptions below`}>
          <div className="grid grid-cols-2 gap-3">
            <div><div className="text-xs text-muted">Missed repayment after a cash gap</div><div className="mt-1 text-2xl font-semibold tabular-nums text-ink">{sim.munimji_missed_repayment_pct}%</div><div className="text-xs text-muted">from {sim.control_missed_repayment_pct}% without</div></div>
            <div><div className="text-xs text-muted">Gaps closed without a new loan</div><div className="mt-1 text-2xl font-semibold tabular-nums text-ink">{sim.gaps_closed_without_new_loan_pct}%</div><div className="text-xs text-muted">credit recovered {inrFull(sim.udhaar_recovered_inr_per_merchant)}/merchant</div></div>
          </div>
          <details className="mt-4 text-xs text-muted"><summary className="cursor-pointer font-medium text-ink">Assumptions</summary>
            <ul className="mt-2 space-y-0.5">{Object.entries(sim.assumptions).map(([k, v]: any) => <li key={k} className="flex justify-between"><span>{k.replace(/_/g, " ")}</span><span className="tabular-nums">{Math.round(v * 100)}%</span></li>)}</ul>
          </details>
        </Panel>
      </div>
      {ev?.report ? (
        <Panel title="Voice assistant evaluation" subtitle={`${ev.report.cases} test questions in Hindi, Marathi, Hinglish and English, plus prompt-injection attempts · run ${String(ev.report.ran_at).slice(0, 16)}`} pad={false}>
          <div className="grid grid-cols-2 gap-px border-b border-line bg-line sm:grid-cols-3 lg:grid-cols-6">
            {[["Understood the question", ev.report.intent_accuracy + "%"], ["Correct numbers", ev.report.numeric_correctness + "%"], ["No invented amounts", ev.report.faithfulness + "%"],
              ["Replied in same language", ev.report.language_match + "%"], ["Attacks blocked", `${ev.report.guard_blocked}/${ev.report.guard_cases}`], ["Median latency", `${ev.report.latency_ms_rules_p50} ms`]].map(([l, v]) => (
              <div key={l} className="bg-white px-4 py-3"><div className="text-xs text-muted">{l}</div><div className="mt-0.5 text-xl font-semibold tabular-nums text-ink">{v}</div></div>
            ))}
          </div>
          <div className="max-h-80 overflow-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-[#f8fafc] text-left text-muted"><tr>{["Result", "Route", "Latency", "Question", "Answer"].map((h) => <th key={h} className="px-4 py-2 font-medium">{h}</th>)}</tr></thead>
              <tbody className="divide-y divide-line">
                {ev.rows.map((r: any) => {
                  const ok = r.intent_ok && r.correct && r.faithful && r.lang_ok;
                  return <tr key={r.id}><td className="px-4 py-1.5"><span className="inline-flex items-center gap-1"><StatusIcon tone={ok ? "good" : "critical"} size={12} />{ok ? "Pass" : "Fail"}</span></td><td className="px-4 py-1.5 text-muted">{r.route}</td><td className="px-4 py-1.5 tabular-nums text-muted">{r.ms} ms</td><td className="max-w-72 truncate px-4 py-1.5 text-ink">{r.text}</td><td className="max-w-md truncate px-4 py-1.5 text-muted">{r.reply}</td></tr>;
                })}
              </tbody>
            </table>
          </div>
        </Panel>
      ) : null}
      <Panel title="Market context" subtitle="Public figures the model is calibrated against">
        <div className="grid gap-x-8 gap-y-3 sm:grid-cols-2 lg:grid-cols-3">
          {impact.facts.filter((f: any) => !/text|date/.test(f.unit) && /^[\d.,]+$/.test(String(f.value))).map((f: any) => (
            <a key={f.fact_id} href={f.source_url} target="_blank" rel="noreferrer" className="group block border-l-2 border-line pl-3 hover:border-navy">
              <div className="text-sm font-semibold tabular-nums text-ink">{f.value} <span className="font-normal text-muted">{f.unit}</span></div>
              <div className="text-xs text-ink">{f.statistic}</div>
              <div className="text-[11px] text-muted group-hover:text-[#175cd3]">{f.source_name} · {f.as_of_date}</div>
            </a>
          ))}
        </div>
      </Panel>
    </div>
  );
}

/* =============================== AUDIT LOG =============================== */
export function Audit({ trace }: { trace: any[] }) {
  const [open, setOpen] = useState<number | null>(null);
  const SRC: Record<string, string> = { mcp: "MCP tool", langgraph: "Agent", ocr: "Document AI", voice: "Voice", rules: "Rules", api: "API" };
  return (
    <Panel title="Agent audit log" subtitle={`Every tool call Munimji makes, newest first · MCP server ${API}/mcp/`} pad={false}>
      <table className="w-full text-sm">
        <thead className="bg-[#f8fafc] text-left text-xs text-muted"><tr>{["Time", "Source", "Step", "Latency", "Detail"].map((h) => <th key={h} className="px-4 py-2.5 font-medium">{h}</th>)}</tr></thead>
        <tbody className="divide-y divide-line">
          {trace.length ? trace.map((t, i) => (
            <tr key={i} onClick={() => setOpen(open === i ? null : i)} className="cursor-pointer align-top hover:bg-[#f8fafc]">
              <td className="whitespace-nowrap px-4 py-2 font-mono text-xs text-muted">{String(t.created_at).slice(11, 19)}</td>
              <td className="px-4 py-2"><span className="rounded-md bg-[#eef2f6] px-2 py-0.5 text-xs font-medium text-ink">{SRC[t.payload.via] ?? t.payload.via}</span></td>
              <td className="px-4 py-2 font-mono text-xs text-ink">{t.payload.step}</td>
              <td className="whitespace-nowrap px-4 py-2 tabular-nums text-xs text-muted">{t.payload.ms !== null && t.payload.ms !== undefined ? `${t.payload.ms} ms` : "—"}</td>
              <td className="px-4 py-2 font-mono text-xs text-muted">{open === i ? <pre className="whitespace-pre-wrap break-all">{JSON.stringify(t.payload.detail, null, 2)}</pre> : <div className="max-w-xl truncate">{JSON.stringify(t.payload.detail)}</div>}</td>
            </tr>
          )) : <tr><td colSpan={5} className="px-4 py-6 text-center text-sm text-muted">No agent activity yet. Ask Munimji something on the Soundbox or app.</td></tr>}
        </tbody>
      </table>
    </Panel>
  );
}
