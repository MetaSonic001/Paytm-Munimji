// Paytm visual language (see context/ui-context.md). Only place with hex values on mobile.
export const C = {
  bg: '#F5F9FC',
  surface: '#FFFFFF',
  tint: '#E8F7FD',
  text: '#0B1F3A',
  muted: '#5B6B7F',
  blue: '#00BAF2',
  navy: '#002E6E',
  navy2: '#0A3C86',
  border: '#E3EBF2',
  danger: '#E5484D',
  dangerBg: '#FDECEC',
  warn: '#F5A524',
  warnBg: '#FFF6E5',
  success: '#12A150',
  successBg: '#E7F7EE',
  white: '#FFFFFF',
};

// Chart series (validated palette shared with the web console: web/components/charts.tsx)
export const SERIES = { paytm: '#2A78D6', other: '#EB6834', cash: '#1BAF7A' };
export const SERIES_LABEL = { paytm: 'Paytm QR', other: 'Other UPI & card', cash: 'Cash' };

export const R = { sm: 8, md: 16, lg: 24 };

export const shadow = {
  shadowColor: '#002E6E',
  shadowOpacity: 0.08,
  shadowRadius: 12,
  shadowOffset: { width: 0, height: 4 },
  elevation: 3,
};

export function inr(n: number | null | undefined): string {
  if (n === null || n === undefined || isNaN(n as number)) return '—';
  const neg = n < 0;
  const s = Math.round(Math.abs(n)).toString();
  let out = s;
  if (s.length > 3) {
    const head = s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ',');
    out = head + ',' + s.slice(-3);
  }
  return (neg ? '-₹' : '₹') + out;
}

export const HI_DAY: Record<string, string> = {
  Mon: 'सोमवार', Tue: 'मंगलवार', Wed: 'बुधवार', Thu: 'गुरुवार', Fri: 'शुक्रवार', Sat: 'शनिवार', Sun: 'रविवार',
};

export function shortDate(iso: string): string {
  const d = new Date(iso + 'T00:00:00');
  return d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
}

/** ₹ in short Indian form: ₹950, ₹12K, ₹1.2L */
export function inrShort(n: number): string {
  const a = Math.abs(n), sg = n < 0 ? '−' : '';
  if (a >= 1e5) return `${sg}₹${(a / 1e5).toFixed(a >= 1e6 ? 0 : 1).replace(/\.0$/, '')}L`;
  if (a >= 1e3) return `${sg}₹${(a / 1e3).toFixed(a >= 1e4 ? 0 : 1).replace(/\.0$/, '')}K`;
  return `${sg}₹${Math.round(a)}`;
}

const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
/** 'Thu 3 Dec' without locale differences between Hermes and web */
export function dayLabel(iso: string, withWeekday = true): string {
  const d = new Date(iso + 'T00:00:00');
  return `${withWeekday ? WD[d.getDay()] + ' ' : ''}${d.getDate()} ${MO[d.getMonth()]}`;
}
export function daysBetween(a: string, b: string): number {
  return Math.round((new Date(b + 'T00:00:00').getTime() - new Date(a + 'T00:00:00').getTime()) / 864e5);
}
