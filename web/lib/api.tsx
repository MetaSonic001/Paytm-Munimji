"use client";
import { useEffect, useRef } from "react";

// Backend runs on the same laptop: use whatever host this page was opened from (works on any Wi-Fi/hotspot).
export const API = (process.env.NEXT_PUBLIC_API_URL ||
  (typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:8000` : "http://localhost:8000")).replace(/\/$/, "");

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
      ws.onmessage = (m) => { try { cb.current(JSON.parse(m.data)); } catch {} };
      ws.onclose = () => { if (alive) t = setTimeout(open, 1500); };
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
