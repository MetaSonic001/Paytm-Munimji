"use client";
import { useEffect, useRef } from "react";

// Backend runs on the same laptop: use whatever host this page was opened from (works on any Wi-Fi/hotspot).
// `?apiport=8001` (testing only) points the page at a second backend without touching the running one.
// Opened through a public tunnel/domain (e.g. cloudflared on :3000), port 8000 isn't reachable, so the page uses
// its own origin and Next proxies /api, /static, /ws and /mcp to the backend (see next.config.ts rewrites).
const apiPort = typeof window !== "undefined" ? (new URLSearchParams(window.location.search).get("apiport") || "8000").replace(/\D/g, "") : "8000";
const isLocalHost = (h: string) =>
  h === "localhost" || h.endsWith(".localhost") || h.endsWith(".local") || /^\d{1,3}(\.\d{1,3}){3}$/.test(h) || h.includes(":");
export const API = (process.env.NEXT_PUBLIC_API_URL ||
  (typeof window === "undefined" ? "http://localhost:8000"
    : isLocalHost(window.location.hostname) ? `${window.location.protocol}//${window.location.hostname}:${apiPort}`
    : window.location.origin)).replace(/\/$/, "");

export async function get<T = any>(path: string): Promise<T> {
  const r = await fetch(API + path, { cache: "no-store" });
  if (!r.ok) throw new Error((await r.text()) || String(r.status));
  return r.json();
}
export async function post<T = any>(path: string, body?: any): Promise<T> {
  const r = await fetch(API + path, {
    method: "POST", headers: { "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new Error((await r.text()) || String(r.status));
  return r.json();
}
export const abs = (u?: string | null) => (u ? (u.startsWith("http") ? u : API + u) : "");
// Pay/QR links from the backend use the laptop's LAN address; through a public tunnel, point them at this page's origin.
export const webUrl = (u: string) => {
  if (typeof window === "undefined" || isLocalHost(window.location.hostname)) return u;
  try { const x = new URL(u); return window.location.origin + x.pathname + x.search; } catch { return u; }
};

export function inr(n?: number | null) {
  if (n === null || n === undefined || isNaN(n)) return "—";
  const neg = n < 0, s = Math.round(Math.abs(n)).toString();
  const out = s.length > 3 ? s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + s.slice(-3) : s;
  return (neg ? "-₹" : "₹") + out;
}

export function useEvents(onEvent: (e: { type: string; payload: any; ts: string }) => void) {
  const cb = useRef(onEvent);
  cb.current = onEvent;
  useEffect(() => {
    let ws: WebSocket | null = null, alive = true, t: any;
    const open = () => {
      ws = new WebSocket(API.replace(/^http/, "ws") + "/ws");
      const local = (type: string) => cb.current({ type, payload: null, ts: new Date().toISOString() });
      // "connected" also fires after a reconnect, so pages can reload what they missed while the backend was down.
      ws.onopen = () => local("connected");
      ws.onmessage = (m) => { try { cb.current(JSON.parse(m.data)); } catch {} };
      ws.onclose = () => { if (alive) { local("disconnected"); t = setTimeout(open, 1500); } };
    };
    open();
    return () => { alive = false; clearTimeout(t); ws?.close(); };
  }, []);
}

export function Wordmark({ light = false, size = 24 }: { light?: boolean; size?: number }) {
  return (
    <span style={{ fontSize: size, fontWeight: 900, letterSpacing: -0.5 }}>
      <span style={{ color: light ? "#fff" : "var(--navy)" }}>pay</span>
      <span style={{ color: "var(--blue)" }}>tm</span>
    </span>
  );
}
