import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, Forecast, Insights, Udhaar, useEvents } from './api';
import { Lang } from './i18n';

export type Narration = { text: string; sub?: string; loading?: boolean } | null;
type Toast = { title: string; body?: string; tone?: 'success' | 'info' | 'warn' } | null;
type Store = {
  forecast: Forecast | null; merchant: any; udhaar: { open_total: number; open_count: number; entries: Udhaar[] } | null;
  activated: boolean; loading: boolean; error: string | null; toast: Toast; payments: any[];
  prefs: any; insights: Insights | null; resetKey: number; notes: { text: string; why?: string; at: Date }[];
  lang: Lang; setLang: (l: Lang) => void; narration: Narration; setNarration: (n: Narration) => void;
  refresh: () => Promise<void>; setToast: (t: Toast) => void;
};
const Ctx = createContext<Store | null>(null);

export function StoreProvider({ children }: { children: React.ReactNode }) {
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [merchant, setMerchant] = useState<any>(null);
  const [udhaar, setUdhaar] = useState<Store['udhaar']>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<Toast>(null);
  const [payments, setPayments] = useState<any[]>([]);
  const [prefs, setPrefs] = useState<any>(null);
  const [insights, setInsights] = useState<Insights | null>(null);
  const [langOverride, setLang] = useState<Lang | null>(null);
  const [narration, setNarration] = useState<Narration>(null);
  const [resetKey, setResetKey] = useState(0);
  const [notes, setNotes] = useState<{ text: string; why?: string; at: Date }[]>([]);

  const refresh = useCallback(async () => {
    try {
      const [f, m, u, p] = await Promise.all([api.forecast(), api.merchant(), api.udhaar(), api.prefs().catch(() => null)]);
      setForecast(f); setMerchant(m); setUdhaar(u); setPrefs(p); setError(null);
      api.insights().then(setInsights).catch(() => {});
    } catch (e: any) {
      setError(`Cannot reach Munimji server. ${e?.message || ''}`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  useEvents((e) => {
    if (e.type === 'payment_received') {
      setPayments((p) => [{ ...e.payload, at: new Date() }, ...p].slice(0, 8));
      const p = e.payload;
      const gapTxt = p.weekday ? (p.gap_after > 0 ? `${p.weekday} gap ₹${p.gap_before.toLocaleString('en-IN')} → ₹${p.gap_after.toLocaleString('en-IN')}`
        : `${p.weekday} is now safe ✓`) : 'No shortfall ahead';
      setToast({ title: `₹${p.amount.toLocaleString('en-IN')} from ${p.customer}`, body: `Ledger updated · ${gapTxt}`, tone: 'success' });
      refresh();
    } else if (e.type === 'soundbox' && e.payload?.kind === 'payment' && !e.payload?.customer?.includes('udhaar')) {
      // walk-in test payment
    } else if (e.type === 'txn') {
      // live money (QR payment, cash, expense...): refresh once even if several arrive together
      clearTimeout((refresh as any)._t); (refresh as any)._t = setTimeout(refresh, 500);
    } else if (e.type === 'alert') {
      setNotes((n) => [{ text: e.payload.text, why: 'alert', at: new Date() }, ...n].slice(0, 10));
      setToast({ title: 'Munimji · alert', body: e.payload.text, tone: 'warn' });
      refresh();
    } else if (e.type === 'munimji_note') {
      // Something the Soundbox kept private (customers may be around): it arrives on the phone instead.
      setNotes((n) => [{ text: e.payload.text, why: e.payload.why, at: new Date() }, ...n].slice(0, 10));
      setToast({ title: 'Munimji · private message', body: e.payload.text, tone: 'info' });
    } else if (e.type === 'demo_reset') {
      setPayments([]); setNotes([]); setLang(null); setNarration(null); setResetKey((k) => k + 1); refresh();
    } else if (['forecast_updated', 'links_sent', 'activated', 'prefs_updated'].includes(e.type)) {
      refresh();
    }
  });

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), toast.title.includes('private') ? 7000 : 3500);
    return () => clearTimeout(t);
  }, [toast]);

  const activated = !!merchant?.profile?.activated;
  const pl = merchant?.profile?.lang;
  const lang: Lang = langOverride ?? (pl === 'mr' || pl === 'en' ? pl : 'hi');
  // Saved on the server too, so Munimji's voice and the Soundbox use the same language.
  const chooseLang = (l: Lang) => { setLang(l); api.setLang(l).catch(() => {}); };
  return (
    <Ctx.Provider value={{ forecast, merchant, udhaar, activated, loading, error, toast, payments, prefs, insights, resetKey, lang, setLang: chooseLang, narration, setNarration, notes, refresh, setToast }}>
      {children}
    </Ctx.Provider>
  );
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error('StoreProvider missing');
  return s;
}
