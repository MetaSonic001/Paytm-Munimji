import Constants from 'expo-constants';
import { useEffect, useRef } from 'react';
import { Platform } from 'react-native';

// The laptop runs both Metro (Expo) and the backend, so reuse the host Expo Go loaded the app from.
// Web build served at <public URL>/app (tunnel): use the page's own origin; the web server proxies /api, /ws, /static.
const metroHost = (Constants.expoConfig?.hostUri || '').split(':')[0];
const webOrigin = () => {
  if (Platform.OS !== 'web' || typeof window === 'undefined') return null;
  const h = window.location.hostname;
  const local = h === 'localhost' || h.endsWith('.local') || /^\d{1,3}(\.\d{1,3}){3}$/.test(h);
  return local ? `${window.location.protocol}//${h}:8000` : window.location.origin;
};
export const API = (process.env.EXPO_PUBLIC_API_URL || webOrigin() || `http://${metroHost || 'localhost'}:8000`).replace(/\/$/, '');

// Native FormData takes {uri, name, type}; a browser needs the actual file bytes (the picker/recorder gives a blob: URL).
async function filePart(uri: string, name: string, type: string): Promise<any> {
  if (Platform.OS !== 'web') return { uri, name, type };
  const blob = await (await fetch(uri)).blob();
  const ext = (blob.type.split('/')[1] || '').split(';')[0];
  return new File([blob], ext ? name.replace(/\.\w+$/, `.${ext}`) : name, { type: blob.type || type });
}

export type Day = {
  date: string; weekday: string; inflow_p10: number; inflow_p50: number; inflow_p90: number; outflow: number;
  outflow_items: { label: string; kind: string; amount: number }[]; balance_p10: number; balance_p50: number;
  balance_p90: number; p_short: number; festival: string; salary_week: boolean; extra_inflow: number; rain_mm: number;
  alert?: string | null; inflow_items?: { label: string; amount: number }[];
};
export type Driver = { label: string; amount: number; type: 'outflow' | 'inflow_dip' | 'opening' | 'inflow' };
export type Shortfall = {
  date: string; weekday: string; probability: number; gap_p50: number; gap_p80: number; days_away: number; drivers: Driver[];
};
export type Forecast = {
  today: string; opening_balance: number; bank_balance: number; cash_in_hand: number; model: string;
  coverage: { score: number; shares: Record<string, number>; sources: Record<string, boolean>; bank_stale_hours?: number | null };
  days: Day[]; shortfall: Shortfall | null; compute_ms: number;
};
export type PlanOption = {
  kind: 'collect_udhaar' | 'split_supplier' | 'credit'; title: string; subtitle: string; amount: number; credit: boolean;
  action_id: number; detail: any; impact?: string;
};
export type Plan = {
  shortfall: Shortfall | null; gap_planned: number; options: PlanOption[]; covered: number; credit_note: string | null;
  noncredit_share: number; narrative?: { en: string; hi: string } | null;
};
export type Udhaar = {
  id: number; customer: string; customer_local: string | null; amount: number; given_date: string; status: string;
};

export type Suggestion = {
  id: string; tone: 'danger' | 'warn' | 'info' | 'success'; icon: string; title: string; title_hi: string; body: string;
  title_l?: Record<string, string>; body_l?: Record<string, string>;
  cta: { label: string; route: string };
};
export type LiveTxn = { id: number; time: string; direction: 'in' | 'out'; amount: number; channel: string; kind: string;
  payer: string | null; app: string | null; note: string | null; ref: string };
export type LiveToday = { date: string; sales: number; count: number; by_channel: { paytm: number; other: number | null; cash: number | null };
  expected_today: number; collected_udhaar: number; spent: number; txns: LiveTxn[]; visible_channels: string[] };
export type Insights = {
  as_of: string; series: { date: string; paytm: number; other: number | null; cash: number | null; total: number; paytm_txns: number }[];
  kpis: { week: number; prev_week: number; week_change_pct: number | null; avg_day: number; paytm_txns_week: number; best_weekday: string;
    best_weekday_avg: number; best_weekday_lift_pct: number | null; slow_weekday: string; salary_week_lift_pct: number | null };
  weekday_avg: { day: string; avg: number }[]; mix_30d: { paytm: number; other: number | null; cash: number | null };
  upcoming: { id: number; payee: string; kind: string; amount: number; due_date: string; flexible: boolean; source: string }[];
  upcoming_total: number; daily_edi: number; edi_lender: string | null; suggestions: Suggestion[];
  today?: LiveToday | null;
  coverage: { score: number; sources: Record<string, boolean> };
};

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(API + path, init);
  if (!r.ok) {
    let msg = `${r.status}`;
    try { msg = (await r.json()).detail || msg; } catch {}
    throw new Error(msg);
  }
  return r.json();
}

export const api = {
  health: () => req<any>('/api/health'),
  merchant: () => req<any>('/api/merchant'),
  forecast: () => req<Forecast>('/api/forecast'),
  onboard: (lang: string, consent_aa: boolean, sb?: { soundbox: boolean; preset: string; answers: string; payment_updates: string },
    hours?: { open_time: string; close_time: string }) =>
    req<any>('/api/onboard', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ lang, consent_aa, ...(sb || {}), ...(hours || {}) }) }),
  setHours: (open_time: string, close_time: string) =>
    req<any>('/api/prefs/hours', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ open_time, close_time }) }),
  addUdhaar: (customer: string, amount: number) =>
    req<any>('/api/udhaar/add', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ customer, amount }) }),
  addBill: (payee: string, amount: number, due_date: string, kind = 'supplier') =>
    req<any>('/api/payables/add', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ payee, amount, due_date, kind }) }),
  callTurn: async (id: number, uri: string) => {
    const fd = new FormData();
    fd.append('lang', 'hi');
    fd.append('file', await filePart(uri, 'turn.m4a', 'audio/m4a'));
    return req<any>(`/api/calls/${id}/turn`, { method: 'POST', body: fd });
  },
  callStart: (id: number) => req<any>(`/api/calls/${id}/start`, { method: 'POST' }),
  callEnd: (id: number) => req<any>(`/api/calls/${id}/end?why=hung%20up`, { method: 'POST' }),
  callDecline: (id: number) => req<any>(`/api/calls/${id}/decline`, { method: 'POST' }),
  callSay: (id: number, text: string) =>
    req<any>(`/api/calls/${id}/say`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text }) }),
  callRahul: (kind = 'merchant_checkin') =>
    req<any>('/api/calls', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ kind, channel: 'phone' }) }),
  prefs: () => req<any>('/api/prefs'),
  setPrefs: (p: { soundbox: boolean; preset: string; answers: string; payment_updates: string }) =>
    req<any>('/api/prefs', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(p) }),
  setLang: (lang: string) => req<any>(`/api/prefs/lang?lang=${lang}`, { method: 'POST' }),
  speakNow: (minutes = 30) => req<any>(`/api/prefs/speak-now?minutes=${minutes}`, { method: 'POST' }),
  briefing: (lang = 'hi') => req<{ text: string; audio_url: string | null; shortfall: Shortfall | null }>(`/api/briefing?lang=${lang}`),
  insights: () => req<Insights>('/api/insights'),
  remind: () => req<{ sent: any[]; skipped: any[] }>('/api/udhaar/remind', { method: 'POST' }),
  explain: (screen: string, lang: string, extra: Record<string, string | number> = {}) =>
    req<{ text: string; text_en: string; audio_url: string; lang: string }>(`/api/explain?screen=${screen}&lang=${lang}` +
      Object.entries(extra).map(([k, v]) => `&${k}=${encodeURIComponent(String(v))}`).join('')),
  udhaar: () => req<{ open_total: number; open_count: number; entries: Udhaar[] }>('/api/udhaar'),
  payables: () => req<{ payables: any[] }>('/api/payables'),
  plan: () => req<{ thread_id: string; plan: Plan }>('/api/plan', { method: 'POST' }),
  approve: (thread_id: string, action_ids: number[]) =>
    req<any>('/api/plan/approve', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ thread_id, action_ids }) }),
  samples: () => req<{ samples: { kind: string; name: string; url: string }[] }>('/api/scan/samples'),
  scanSample: (kind: string, name: string) =>
    req<any>('/api/scan/sample', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ kind, name }) }),
  scanUpload: async (kind: string, uri: string) => {
    const fd = new FormData();
    fd.append('kind', kind);
    fd.append('file', await filePart(uri, 'scan.jpg', 'image/jpeg'));
    return req<any>('/api/scan', { method: 'POST', body: fd });
  },
  confirmScan: (kind: string, data: any) =>
    req<any>('/api/scan/confirm', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ kind, data }) }),
  cash: (cash_in: number, cash_out: number, note = '') =>
    req<any>('/api/cash', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cash_in, cash_out, note }) }),
  ask: (text: string, lang = 'hi') =>
    req<any>('/api/ask', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text, lang }) }),
  voice: async (uri: string, lang = 'hi') => {
    const fd = new FormData();
    fd.append('lang', lang);
    fd.append('file', await filePart(uri, 'voice.m4a', 'audio/m4a'));
    return req<any>('/api/voice', { method: 'POST', body: fd });
  },
  reset: () => req<any>('/api/demo/reset', { method: 'POST' }),
  aaRefresh: () => req<any>('/api/aa/refresh', { method: 'POST' }),
};

export const abs = (u?: string | null) => (u ? (u.startsWith('http') ? u : API + u) : null);

/** Subscribe to backend realtime events. */
export function useEvents(onEvent: (e: { type: string; payload: any }) => void) {
  const cb = useRef(onEvent);
  cb.current = onEvent;
  useEffect(() => {
    let ws: WebSocket | null = null;
    let alive = true;
    let timer: any;
    const open = () => {
      ws = new WebSocket(API.replace(/^http/, 'ws') + '/ws');
      ws.onmessage = (m) => { try { cb.current(JSON.parse(m.data)); } catch {} };
      ws.onclose = () => { if (alive) timer = setTimeout(open, 1500); };
    };
    open();
    return () => { alive = false; clearTimeout(timer); ws?.close(); };
  }, []);
}
