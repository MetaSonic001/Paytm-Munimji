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
