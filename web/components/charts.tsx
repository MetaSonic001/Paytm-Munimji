"use client";
/* Small, dependency-free chart kit for the console.
   Rules (dataviz skill): one y-axis, recessive grid, 2px lines, legend for >=2 series, crosshair + tooltip on hover,
   text in ink colours (never the series colour), status colours only for state. */
import { useEffect, useMemo, useRef, useState } from "react";

export const SERIES = { paytm: "#2a78d6", other: "#eb6834", cash: "#1baf7a" } as const;   // validated (light) 3-slot order
export const STATUS = { good: "#0ca30c", warning: "#fab219", serious: "#ec835a", critical: "#d03b3b", neutral: "#8a94a3" } as const;

/* ---------- number & date formatting (Indian system) ---------- */
export function inrCompact(n: number) {
  const a = Math.abs(n), s = n < 0 ? "-" : "";
  if (a >= 1e7) return `${s}₹${(a / 1e7).toFixed(a >= 1e8 ? 0 : 1)} Cr`;
  if (a >= 1e5) return `${s}₹${(a / 1e5).toFixed(a >= 1e6 ? 0 : 1)} L`;
  if (a >= 1e3) return `${s}₹${(a / 1e3).toFixed(a >= 1e4 ? 0 : 1)}K`;
  return `${s}₹${Math.round(a)}`;
}
export function inrFull(n?: number | null) {
  if (n === null || n === undefined || isNaN(n)) return "—";
  return (n < 0 ? "-₹" : "₹") + Math.round(Math.abs(n)).toLocaleString("en-IN");
}
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const dShort = (iso: string) => { const [, m, d] = iso.split("-"); return `${+d} ${MON[+m - 1]}`; };
export const dLong = (iso: string) => { const [y, m, d] = iso.split("-"); return `${+d} ${MON[+m - 1]} ${y}`; };

/** Trailing n-day average per key (first n-1 days use what's available). */
export function rolling<T extends Record<string, any>>(rows: T[], keys: string[], n = 7): T[] {
  return rows.map((r, i) => {
    const win = rows.slice(Math.max(0, i - n + 1), i + 1), o: any = { ...r };
    keys.forEach((k) => { o[k] = win.reduce((a, b) => a + (b[k] || 0), 0) / win.length; });
    return o;
  });
}

function niceTicks(max: number, count = 4) {
  if (max <= 0) return [0];
  const raw = max / count, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = 0; v <= max * 1.0001 + step * 0.5 && out.length < 8; v += step) out.push(v);
  if (out[out.length - 1] < max) out.push(out[out.length - 1] + step);
  return out;
}

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [w, setW] = useState(640);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(240, e.contentRect.width)));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

export type Series = { key: string; label: string; color: string; dash?: boolean };

export function Legend({ series }: { series: Series[] }) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
      {series.map((s) => (
        <span key={s.key} className="inline-flex items-center gap-1.5">
          <svg width="16" height="8"><line x1="0" y1="4" x2="16" y2="4" stroke={s.color} strokeWidth="2" strokeDasharray={s.dash ? "3 2" : undefined} /></svg>
          {s.label}
        </span>
      ))}
    </div>
  );
}

/* ---------- Line chart: time series, optional uncertainty band, event markers ---------- */
export function LineChart({
  data, series, height = 240, yFormat = inrCompact, band, markers = [], tooltipFormat = inrFull, zeroBased = true,
}: {
  data: Record<string, any>[]; series: Series[]; height?: number; yFormat?: (n: number) => string;
  band?: { lo: string; hi: string; color: string; label: string }; markers?: { date: string; label: string; color: string }[];
  tooltipFormat?: (n: number) => string; zeroBased?: boolean;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const pad = { l: 56, r: 16, t: 12, b: 26 };
  const iw = width - pad.l - pad.r, ih = height - pad.t - pad.b;
  const { ticks, max, min } = useMemo(() => {
    const vals = data.flatMap((d) => [...series.map((s) => d[s.key]), ...(band ? [d[band.hi], d[band.lo]] : [])]).filter((v) => typeof v === "number");
    const hi = Math.max(...vals, 1), lo = zeroBased ? 0 : Math.min(...vals, 0);
    const t = niceTicks(hi - lo).map((v) => v + lo);
    return { ticks: t, max: t[t.length - 1], min: lo };
  }, [data, series, band, zeroBased]);
  const x = (i: number) => pad.l + (data.length < 2 ? iw / 2 : (i * iw) / (data.length - 1));
  const y = (v: number) => pad.t + ih - ((v - min) / (max - min || 1)) * ih;
  const path = (k: string) => data.map((d, i) => (typeof d[k] === "number" ? `${i && typeof data[i - 1][k] === "number" ? "L" : "M"}${x(i).toFixed(1)},${y(d[k]).toFixed(1)}` : "")).join(" ");
  const bandPath = band ? (() => {
    const pts = data.map((d, i) => [i, d[band.hi], d[band.lo]] as const).filter(([, h, l]) => typeof h === "number" && typeof l === "number");
    if (!pts.length) return "";
    return `M${pts.map(([i, h]) => `${x(i)},${y(h)}`).join(" L")} L${[...pts].reverse().map(([i, , l]) => `${x(i)},${y(l)}`).join(" L")} Z`;
  })() : "";
  const xTickIdx = useMemo(() => {
    const n = data.length, want = Math.max(2, Math.floor(iw / 90));
    const step = Math.max(1, Math.round((n - 1) / (want - 1)));
    const idx: number[] = [];
    for (let i = 0; i < n; i += step) idx.push(i);
    if (idx[idx.length - 1] !== n - 1 && n - 1 - idx[idx.length - 1] < step / 2) idx.pop();
    if (idx[idx.length - 1] !== n - 1) idx.push(n - 1);
    return idx;
  }, [data.length, iw]);

  const onMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const r = (e.currentTarget as SVGSVGElement).getBoundingClientRect();
    const px = e.clientX - r.left - pad.l;
    setHover(Math.max(0, Math.min(data.length - 1, Math.round((px / iw) * (data.length - 1)))));
  };
  const h = hover !== null ? data[hover] : null;

  return (
    <div ref={ref} className="relative w-full select-none">
      <svg width={width} height={height} onPointerMove={onMove} onPointerLeave={() => setHover(null)} role="img">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.l} x2={width - pad.r} y1={y(t)} y2={y(t)} stroke="#e8edf2" strokeWidth={1} />
            <text x={pad.l - 8} y={y(t)} dy="0.32em" textAnchor="end" fontSize={11} fill="#6b7787">{yFormat(t)}</text>
          </g>
        ))}
        {xTickIdx.map((i) => (
          <text key={i} x={x(i)} y={height - 6} textAnchor={i === 0 ? "start" : i === data.length - 1 ? "end" : "middle"} fontSize={11} fill="#6b7787">{dShort(data[i].date)}</text>
        ))}
        {band && bandPath ? <path d={bandPath} fill={band.color} opacity={0.14} /> : null}
        {markers.map((m) => {
          const i = data.findIndex((d) => d.date === m.date);
          return i < 0 ? null : <line key={m.date + m.label} x1={x(i)} x2={x(i)} y1={pad.t} y2={pad.t + ih} stroke={m.color} strokeWidth={1} strokeDasharray="3 3" />;
        })}
        {series.map((s) => <path key={s.key} d={path(s.key)} fill="none" stroke={s.color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={s.dash ? "4 3" : undefined} />)}
        {h ? (
          <g>
            <line x1={x(hover!)} x2={x(hover!)} y1={pad.t} y2={pad.t + ih} stroke="#9aa5b4" strokeWidth={1} />
            {series.map((s) => typeof h[s.key] === "number" ? <circle key={s.key} cx={x(hover!)} cy={y(h[s.key])} r={4} fill={s.color} stroke="#fff" strokeWidth={2} /> : null)}
          </g>
        ) : null}
        <rect x={pad.l} y={pad.t} width={iw} height={ih} fill="transparent" />
      </svg>
      {h ? (
        <div className="pointer-events-none absolute top-2 z-10 min-w-44 rounded-lg border border-line bg-white px-3 py-2 text-xs shadow-lg"
          style={{ left: Math.min(Math.max(x(hover!) + 12, 0), width - 190) }}>
          <div className="mb-1 font-semibold text-ink">{dLong(h.date)}</div>
          {series.map((s) => typeof h[s.key] === "number" ? (
            <div key={s.key} className="flex items-center justify-between gap-4">
              <span className="inline-flex items-center gap-1.5 text-muted"><span className="h-2 w-2 rounded-full" style={{ background: s.color }} />{s.label}</span>
              <span className="font-semibold tabular-nums text-ink">{tooltipFormat(h[s.key])}</span>
            </div>
          ) : null)}
          {band && typeof h[band.lo] === "number" ? <div className="mt-1 text-muted">{band.label}: {tooltipFormat(h[band.lo])} – {tooltipFormat(h[band.hi])}</div> : null}
          {markers.filter((m) => m.date === h.date).map((m) => <div key={m.label} className="mt-1 font-medium text-ink">{m.label}</div>)}
        </div>
      ) : null}
    </div>
  );
}

/* ---------- Column chart: counts per day ---------- */
export function ColumnChart({ data, valueKey, label, color = "#5b6b7f", height = 140 }: {
  data: Record<string, any>[]; valueKey: string; label: string; color?: string; height?: number;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const pad = { l: 36, r: 8, t: 8, b: 22 };
  const iw = width - pad.l - pad.r, ih = height - pad.t - pad.b;
  const ticks = niceTicks(Math.max(...data.map((d) => d[valueKey] || 0), 1), 3), max = ticks[ticks.length - 1];
  const bw = iw / data.length, gap = Math.min(2, bw * 0.3);
  return (
    <div ref={ref} className="relative w-full">
      <svg width={width} height={height} onPointerLeave={() => setHover(null)}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={pad.l} x2={width - pad.r} y1={pad.t + ih - (t / max) * ih} y2={pad.t + ih - (t / max) * ih} stroke="#e8edf2" />
            <text x={pad.l - 6} y={pad.t + ih - (t / max) * ih} dy="0.32em" textAnchor="end" fontSize={11} fill="#6b7787">{t}</text>
          </g>
        ))}
        {data.map((d, i) => {
          const v = d[valueKey] || 0, hh = (v / max) * ih;
          return (
            <g key={i} onPointerEnter={() => setHover(i)}>
              <rect x={pad.l + i * bw} y={pad.t} width={bw} height={ih} fill="transparent" />
              <rect x={pad.l + i * bw + gap / 2} y={pad.t + ih - hh} width={Math.max(1, bw - gap)} height={hh} rx={Math.min(2, bw / 4)}
                fill={color} opacity={hover === null || hover === i ? 1 : 0.45} />
            </g>
          );
        })}
        <text x={pad.l} y={height - 6} fontSize={11} fill="#6b7787">{dShort(data[0]?.date ?? "2026-01-01")}</text>
        <text x={width - pad.r} y={height - 6} fontSize={11} fill="#6b7787" textAnchor="end">{dShort(data[data.length - 1]?.date ?? "2026-01-01")}</text>
      </svg>
      {hover !== null ? (
        <div className="pointer-events-none absolute top-0 rounded-lg border border-line bg-white px-3 py-1.5 text-xs shadow-lg"
          style={{ left: Math.min(pad.l + hover * bw + 8, width - 160) }}>
          <div className="font-semibold text-ink">{dLong(data[hover].date)}</div>
          <div className="text-muted">{label}: <b className="text-ink tabular-nums">{data[hover][valueKey]}</b></div>
        </div>
      ) : null}
    </div>
  );
}

/* ---------- Sparkline for table rows ---------- */
export function Sparkline({ values, width = 96, height = 28 }: { values: number[]; width?: number; height?: number }) {
  if (!values?.length) return <span className="text-xs text-muted">—</span>;
  const max = Math.max(...values, 1), min = Math.min(...values, 0);
  const x = (i: number) => 2 + (i * (width - 4)) / Math.max(1, values.length - 1);
  const y = (v: number) => 2 + (height - 4) - ((v - min) / (max - min || 1)) * (height - 4);
  const first = values.slice(0, 7).reduce((a, b) => a + b, 0), last = values.slice(-7).reduce((a, b) => a + b, 0);
  const down = last < first * 0.85;
  const c = down ? STATUS.critical : "#5b6b7f";
  return (
    <svg width={width} height={height} aria-label={`28-day sales trend ${down ? "falling" : "steady"}`}>
      <path d={values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ")} fill="none" stroke={c} strokeWidth={1.5} strokeLinejoin="round" />
      <circle cx={x(values.length - 1)} cy={y(values[values.length - 1])} r={2.5} fill={c} />
    </svg>
  );
}

/* ---------- Horizontal bar list (sorted categories) ---------- */
export function BarList({ rows, format = (n: number) => n.toLocaleString("en-IN") }: {
  rows: { key: string; label: string; value: number; color: string; note?: string; icon?: React.ReactNode }[]; format?: (n: number) => string;
}) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (
    <div className="space-y-2.5">
      {rows.map((r) => (
        <div key={r.key} className="group">
          <div className="mb-1 flex items-baseline justify-between gap-3 text-sm">
            <span className="flex items-center gap-2 font-medium text-ink">{r.icon}{r.label}</span>
            <span className="shrink-0 tabular-nums text-ink"><b>{format(r.value)}</b>{r.note ? <span className="ml-2 text-xs text-muted">{r.note}</span> : null}</span>
          </div>
          <div className="h-2 rounded-full bg-[#eef2f6]">
            <div className="h-2 rounded-full" style={{ width: `${Math.max(1.5, (r.value / max) * 100)}%`, background: r.color }} />
          </div>
        </div>
      ))}
    </div>
  );
}
