import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, Forecast, Udhaar, useEvents } from './api';

type Toast = { title: string; body?: string; tone?: 'success' | 'info' | 'warn' } | null;
type Store = {
  forecast: Forecast | null; merchant: any; udhaar: { open_total: number; open_count: number; entries: Udhaar[] } | null;
  activated: boolean; loading: boolean; error: string | null; toast: Toast; payments: any[];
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

  const refresh = useCallback(async () => {
    try {
      const [f, m, u] = await Promise.all([api.forecast(), api.merchant(), api.udhaar()]);
      setForecast(f); setMerchant(m); setUdhaar(u); setError(null);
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
    } else if (['forecast_updated', 'links_sent', 'activated', 'demo_reset'].includes(e.type)) {
      refresh();
    }
  });

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(t);
  }, [toast]);

  const activated = !!merchant?.profile?.activated;
  return (
    <Ctx.Provider value={{ forecast, merchant, udhaar, activated, loading, error, toast, payments, refresh, setToast }}>
      {children}
    </Ctx.Provider>
  );
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error('StoreProvider missing');
  return s;
}
