"use client";
/* Shared console building blocks: status mapping, icons, tiles, panels, chips. */
import React from "react";
import { STATUS } from "@/components/charts";

export type Diag = "healthy" | "seasonal" | "growth" | "qr_diversion" | "device_issue" | "temporary_disruption" | "genuine_decline";

export const DIAG: Record<Diag, { label: string; tone: keyof typeof STATUS; short: string }> = {
  healthy: { label: "Healthy", tone: "good", short: "Healthy" },
  seasonal: { label: "Seasonal dip", tone: "neutral", short: "Seasonal" },
  growth: { label: "Growing", tone: "good", short: "Growing" },
  qr_diversion: { label: "Payments moved to another QR", tone: "warning", short: "QR diversion" },
  device_issue: { label: "Soundbox offline", tone: "warning", short: "Device offline" },
  temporary_disruption: { label: "Temporary disruption", tone: "serious", short: "Disruption" },
  genuine_decline: { label: "Sustained decline", tone: "critical", short: "Decline" },
};

export function StatusIcon({ tone, size = 14 }: { tone: keyof typeof STATUS; size?: number }) {
  const c = STATUS[tone];
  if (tone === "good") return <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden><circle cx="8" cy="8" r="7" fill={c} /><path d="M4.8 8.2l2.1 2.1 4.3-4.4" stroke="#fff" strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>;
  if (tone === "neutral") return <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden><circle cx="8" cy="8" r="7" fill={c} /><rect x="4.5" y="7.1" width="7" height="1.8" rx=".9" fill="#fff" /></svg>;
  if (tone === "warning") return <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden><path d="M8 1.2l7 12.6H1z" fill={c} /><rect x="7.15" y="5.4" width="1.7" height="4.6" rx=".85" fill="#3d2a00" /><circle cx="8" cy="11.8" r="1" fill="#3d2a00" /></svg>;
  if (tone === "serious") return <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden><rect x="1.5" y="1.5" width="13" height="13" rx="3" fill={c} /><rect x="7.15" y="4.2" width="1.7" height="5.2" rx=".85" fill="#fff" /><circle cx="8" cy="11.6" r="1" fill="#fff" /></svg>;
  return <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden><path d="M5.2 1h5.6L15 5.2v5.6L10.8 15H5.2L1 10.8V5.2z" fill={c} /><rect x="7.15" y="4" width="1.7" height="5.4" rx=".85" fill="#fff" /><circle cx="8" cy="11.6" r="1" fill="#fff" /></svg>;
}

export function DiagBadge({ d, conf }: { d: Diag; conf?: number }) {
  const m = DIAG[d];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-sm text-ink">
      <StatusIcon tone={m.tone} />{m.label}{conf !== undefined && conf < 0.8 ? <span className="rounded bg-[#eef2f6] px-1.5 text-[11px] font-medium text-muted">{conf < 0.6 ? "low confidence" : "medium confidence"}</span> : null}
    </span>
  );
}

const PRI: Record<string, string> = { P1: "bg-[#fbe9e9] text-[#9b1c1c] ring-[#f3c4c4]", P2: "bg-[#fff3df] text-[#7a4b00] ring-[#f6dcae]", P3: "bg-[#eef2f6] text-[#3f4b5b] ring-[#dde4ec]" };
export const Priority = ({ p }: { p: string }) => <span className={`inline-flex h-6 min-w-8 items-center justify-center rounded-md px-1.5 text-xs font-semibold ring-1 ring-inset ${PRI[p] ?? PRI.P3}`}>{p}</span>;

export function Panel({ title, subtitle, right, children, className = "", pad = true }: { title?: React.ReactNode; subtitle?: React.ReactNode; right?: React.ReactNode; children: React.ReactNode; className?: string; pad?: boolean }) {
  return (
    <section className={`rounded-xl border border-line bg-white ${className}`}>
      {title ? (
        <header className="flex flex-wrap items-start justify-between gap-2 border-b border-line px-5 py-3.5">
          <div><h2 className="text-[15px] font-semibold text-ink">{title}</h2>{subtitle ? <p className="mt-0.5 text-xs text-muted">{subtitle}</p> : null}</div>
          {right}
        </header>
      ) : null}
      <div className={pad ? "p-5" : ""}>{children}</div>
    </section>
  );
}

export function Stat({ label, value, sub, delta, tone }: { label: string; value: React.ReactNode; sub?: React.ReactNode; delta?: { v: number; goodWhenUp: boolean } | null; tone?: "critical" }) {
  const up = delta ? delta.v >= 0 : false, good = delta ? up === delta.goodWhenUp : true;
  return (
    <div className="rounded-xl border border-line bg-white px-4 py-3.5">
      <div className="text-xs font-medium text-muted">{label}</div>
      <div className={`mt-1 text-2xl font-semibold tracking-tight tabular-nums ${tone === "critical" ? "text-[#b42318]" : "text-ink"}`}>{value}</div>
      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
        {delta ? (
          <span className={`inline-flex items-center gap-0.5 font-semibold ${good ? "text-[#067647]" : "text-[#b42318]"}`}>
            <svg width="10" height="10" viewBox="0 0 10 10" aria-hidden><path d={up ? "M5 1.5l3.5 5h-7z" : "M5 8.5l3.5-5h-7z"} fill="currentColor" /></svg>
            {Math.abs(delta.v * 100).toFixed(1)}%
          </span>
        ) : null}
        {sub}
      </div>
    </div>
  );
}

export function Chip({ active, onClick, children, count }: { active?: boolean; onClick?: () => void; children: React.ReactNode; count?: number }) {
  return (
    <button onClick={onClick} className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-sm font-medium transition ${active ? "border-navy bg-navy text-white" : "border-line bg-white text-ink hover:border-[#c5d2df]"}`}>
      {children}{count !== undefined ? <span className={`rounded px-1.5 text-xs tabular-nums ${active ? "bg-white/20" : "bg-[#eef2f6] text-muted"}`}>{count}</span> : null}
    </button>
  );
}

export const pct = (v?: number | null, digits = 0) => (v === null || v === undefined ? "—" : `${v > 0 ? "+" : ""}${(v * 100).toFixed(digits)}%`);
export const titleCase = (s: string) => s.replace(/(^|\s)\S/g, (c) => c.toUpperCase());
