import { Ionicons } from '@expo/vector-icons';
import React, { useState } from 'react';
import { LayoutChangeEvent, Pressable, Text, View } from 'react-native';
import Svg, { Circle, ClipPath, Defs, G, Line, LinearGradient, Path, Rect, Stop, Text as SvgText } from 'react-native-svg';
import { Day } from '../lib/api';
import { chanceWords, dayL, inrWords, Key, labelL, weekdayInitial } from '../lib/i18n';
import { C, inr } from '../lib/theme';
import { FONT, LegendRow, niceTicks } from './charts';
import { SuniyeButton, useT } from './Suniye';

type Risk = 'safe' | 'tight' | 'short';
export const riskOf = (d: Day): Risk => (d.p_short >= 0.5 ? 'short' : d.p_short >= 0.2 ? 'tight' : 'safe');
const RISK: Record<Risk, { bg: string; fg: string; k: Key }> = {
  safe: { bg: C.successBg, fg: C.success, k: 'r_safe' },
  tight: { bg: C.warnBg, fg: '#9A6200', k: 'r_tight' },
  short: { bg: C.dangerBg, fg: C.danger, k: 'r_short' },
};
const ROUTINE = new Set(['daily_expense', 'edi']);

/** Two-week calendar: every day coloured by the chance that money runs short. Readable without numbers. */
function RiskCalendar({ days, sel, onSel }: { days: Day[]; sel: number; onSel: (i: number) => void }) {
  const { t, lang } = useT();
  const rows = [days.slice(0, 7), days.slice(7, 14)];
  return (
    <View style={{ gap: 6, marginBottom: 12 }}>
      {rows.map((r, ri) => (
        <View key={ri} style={{ flexDirection: 'row', gap: 6 }}>
          {r.map((d, j) => {
            const i = ri * 7 + j, rk = RISK[riskOf(d)], on = i === sel;
            const bigPay = d.outflow_items.some((o) => !ROUTINE.has(o.kind));
            return (
              <Pressable key={d.date} onPress={() => onSel(i)} accessibilityLabel={`${dayL(d.date, lang)}: ${t(rk.k)}`}
                style={{ flex: 1, alignItems: 'center', paddingVertical: 6, borderRadius: 10, backgroundColor: rk.bg, borderWidth: 2, borderColor: on ? C.navy : 'transparent' }}>
                <Text style={{ fontSize: 10, color: C.muted, fontWeight: '700' }} numberOfLines={1}>{i === 0 ? t('today') : weekdayInitial(d.date, lang)}</Text>
                <Text style={{ fontSize: 16, fontWeight: '900', color: rk.fg }}>{new Date(d.date + 'T00:00:00').getDate()}</Text>
                <View style={{ width: 5, height: 5, borderRadius: 3, marginTop: 2, backgroundColor: bigPay ? C.navy : 'transparent' }} />
              </Pressable>
            );
          })}
        </View>
      ))}
      <LegendRow items={[{ color: C.success, label: t('r_safe') }, { color: C.warn, label: t('r_tight') }, { color: C.danger, label: t('r_short') }, { color: C.navy, label: t('big_pay') }]} />
    </View>
  );
}

/** 14-day projected money in hand: likely line, good/bad-day range, ₹0 line, tap any day for the full breakdown. */
export function ForecastChart({ days, shortDate }: { days: Day[]; shortDate?: string | null }) {
  const { t, lang } = useT();
  const [w, setW] = useState(320);
  const si = shortDate ? days.findIndex((d) => d.date === shortDate) : -1;
  const [sel, setSel] = useState<number>(si >= 0 ? si : 0);
  if (!days.length) return null;
  const h = 190, padL = 56, padR = 10, padT = 30, padB = 22;
  const tk = niceTicks(Math.min(0, ...days.map((d) => d.balance_p10)), Math.max(...days.map((d) => d.balance_p90)), 4);
  const lo = tk[0], hi = tk[tk.length - 1];
  const x = (i: number) => padL + (i * (w - padL - padR)) / (days.length - 1);
  const y = (v: number) => padT + ((hi - v) * (h - padT - padB)) / (hi - lo || 1);
  const pathOf = (k: 'balance_p10' | 'balance_p50' | 'balance_p90') => days.map((d, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(d[k]).toFixed(1)}`).join(' ');
  const band = pathOf('balance_p90') + ' ' + days.slice().reverse().map((d, j) => `L${x(days.length - 1 - j)},${y(d.balance_p10)}`).join(' ') + ' Z';
  const line = pathOf('balance_p50');
  const area = `${line} L${x(days.length - 1)},${y(0)} L${x(0)},${y(0)} Z`;
  const fd = days[sel];
  const rk = RISK[riskOf(fd)];
  const colW = (w - padL - padR) / Math.max(1, days.length - 1);
  const bx = Math.min(Math.max(x(sel), padL + 48), w - padR - 48);
  const val = fd.balance_p50;
  const money = (v: number) => (v < 0 ? t('x_short', { x: inr(-v) }) : t('x_hand', { x: inr(v) }));

  return (
    <View>
      <RiskCalendar days={days} sel={sel} onSel={setSel} />
      <View onLayout={(e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width)}>
        <Svg width={w} height={h}>
          <Defs>
            <LinearGradient id="fUp" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={C.navy} stopOpacity={0.22} /><Stop offset="1" stopColor={C.navy} stopOpacity={0.02} /></LinearGradient>
            <LinearGradient id="fDn" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={C.danger} stopOpacity={0.04} /><Stop offset="1" stopColor={C.danger} stopOpacity={0.3} /></LinearGradient>
            <ClipPath id="above"><Rect x={0} y={0} width={w} height={y(0)} /></ClipPath>
            <ClipPath id="below"><Rect x={0} y={y(0)} width={w} height={h} /></ClipPath>
          </Defs>
          {tk.map((v) => (
            <G key={v}>
              <Line x1={padL} x2={w - padR} y1={y(v)} y2={y(v)} stroke={v === 0 ? C.danger : '#EDF1F5'} strokeWidth={1} strokeDasharray={v === 0 ? '4 4' : undefined} />
              <SvgText x={padL - 6} y={y(v) + 3.5} fontSize={10} fill={v === 0 ? C.danger : C.muted} textAnchor="end" fontFamily={FONT}>{inr(v)}</SvgText>
            </G>
          ))}
          <Path d={band} fill="#9CC7F0" opacity={0.28} />
          <Path d={area} fill="url(#fUp)" clipPath="url(#above)" />
          <Path d={area} fill="url(#fDn)" clipPath="url(#below)" />
          <Path d={line} stroke={C.navy} strokeWidth={2} fill="none" strokeLinejoin="round" strokeLinecap="round" />
          {days.map((d, i) => (d.outflow_items.some((o) => !ROUTINE.has(o.kind))
            ? <Circle key={'p' + i} cx={x(i)} cy={h - padB} r={3} fill={C.navy} stroke={C.white} strokeWidth={1.5} /> : null))}
          <Line x1={x(sel)} x2={x(sel)} y1={padT - 4} y2={h - padB} stroke={rk.fg} strokeWidth={1} strokeDasharray="2 3" />
          <Circle cx={x(sel)} cy={y(val)} r={5.5} fill={val < 0 ? C.danger : C.navy} stroke={C.white} strokeWidth={2} />
          <Rect x={bx - 48} y={2} width={96} height={20} rx={10} fill={val < 0 ? C.danger : C.navy} />
          <SvgText x={bx} y={16} fontSize={11} fontWeight="700" fill={C.white} textAnchor="middle" fontFamily={FONT}>
            {val < 0 ? t('x_short', { x: inrWords(-val, lang) }) : inrWords(val, lang)}
          </SvgText>
          {days.map((d, i) => (i === 0 || i === sel || (i % 4 === 0 && Math.abs(i - sel) > 1) ? (
            <SvgText key={d.date} x={Math.min(Math.max(x(i), padL + 12), w - padR - 16)} y={h - 5} fontSize={10} fontFamily={FONT}
              fill={i === sel ? C.text : C.muted} textAnchor="middle" fontWeight={i === sel ? '700' : 'normal'}>
              {i === 0 ? t('today') : dayL(d.date, lang, false)}
            </SvgText>
          ) : null))}
        </Svg>
        <View style={{ position: 'absolute', left: padL - colW / 2, top: 0, height: h, width: w - padL - padR + colW, flexDirection: 'row' }}>
          {days.map((d, i) => <Pressable key={'hit' + i} accessibilityLabel={dayL(d.date, lang)} onPress={() => setSel(i)} style={{ flex: 1 }} />)}
        </View>
      </View>
      <LegendRow items={[{ color: C.navy, label: t('likely_line'), shape: 'line' }, { color: '#BBD8F4', label: t('range') }]} />

      {/* the selected day, explained */}
      <View style={{ marginTop: 12, borderRadius: 14, borderWidth: 1, borderColor: C.border, overflow: 'hidden' }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 12, backgroundColor: rk.bg, gap: 8 }}>
          <View style={{ flex: 1 }}>
            <Text style={{ fontWeight: '800', color: C.text, fontSize: 15 }}>{dayL(fd.date, lang)}{sel === 0 ? ` · ${t('today')}` : ''}</Text>
            <Text style={{ fontSize: 12, color: rk.fg, fontWeight: '700' }}>{t(rk.k)}{fd.p_short >= 0.05 ? ` · ${chanceWords(fd.p_short, lang)} (${Math.round(fd.p_short * 100)}%)` : ''}</Text>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={{ fontSize: 11, color: C.muted }}>{val < 0 ? t('short_by') : t('in_hand')}</Text>
            <Text style={{ fontWeight: '900', fontSize: 18, color: val < 0 ? C.danger : C.text }}>{inr(Math.abs(val))}</Text>
          </View>
        </View>
        <View style={{ padding: 12, gap: 8 }}>
          <Row2 icon="arrow-down-circle" color={C.success} label={`${t('exp_sales')}${fd.salary_week ? ` · ${t('salary_week')}` : ''}${fd.festival ? ` · ${fd.festival}` : ''}`} value={`+${inr(fd.inflow_p50)}`} />
          {(fd.inflow_items ?? []).map((x, k) => <Row2 key={'in' + k} icon="arrow-down-circle" color={C.success} label={x.label} value={`+${inr(x.amount)}`} strong />)}
          {fd.extra_inflow && !(fd.inflow_items ?? []).length ? <Row2 icon="people" color={C.success} label={t('udhaar_back')} value={`+${inr(fd.extra_inflow)}`} /> : null}
          {fd.alert ? <Row2 icon="warning" color={C.danger} label={fd.alert} value="" strong /> : null}
          {fd.outflow_items.map((o, k) => (
            <Row2 key={k} icon={ROUTINE.has(o.kind) ? 'remove-circle-outline' : 'arrow-up-circle'} color={ROUTINE.has(o.kind) ? C.muted : C.danger}
              label={labelL(o.label, lang)} value={`−${inr(o.amount)}`} strong={!ROUTINE.has(o.kind)} />
          ))}
          {fd.rain_mm >= 10 ? <Row2 icon="rainy" color={C.muted} label={t('rain_line', { mm: Math.round(fd.rain_mm) })} value="" /> : null}
          <Text style={{ fontSize: 11, color: C.muted }}>{t('bad_good', { a: money(fd.balance_p10), b: money(fd.balance_p90) })}</Text>
          <SuniyeButton screen="day" extra={{ day: fd.date }} small />
        </View>
      </View>
    </View>
  );
}

function Row2({ icon, color, label, value, strong }: { icon: any; color: string; label: string; value: string; strong?: boolean }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
      <Ionicons name={icon} size={16} color={color} />
      <Text style={{ flex: 1, color: C.text, fontWeight: strong ? '700' : '400' }} numberOfLines={1}>{label}</Text>
      <Text style={{ color: strong ? C.danger : C.text, fontWeight: strong ? '800' : '600' }}>{value}</Text>
    </View>
  );
}
