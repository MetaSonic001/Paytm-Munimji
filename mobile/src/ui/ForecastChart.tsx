import React, { useState } from 'react';
import { LayoutChangeEvent, Platform, Pressable, Text, View } from 'react-native';
import Svg, { Circle, G, Line, Path, Rect, Text as SvgText } from 'react-native-svg';
import { Day } from '../lib/api';
import { C, inr } from '../lib/theme';

const FONT = Platform.select({ web: 'system-ui, -apple-system, Segoe UI, sans-serif', default: undefined });
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** ₹ in short Indian form for axis labels: ₹12K, ₹1.2L */
function short(n: number) {
  const a = Math.abs(n), s = n < 0 ? '−' : '';
  if (a >= 1e5) return `${s}₹${(a / 1e5).toFixed(a >= 1e6 ? 0 : 1)}L`;
  if (a >= 1e3) return `${s}₹${Math.round(a / 1e3)}K`;
  return `${s}₹${Math.round(a)}`;
}
function ticks(min: number, max: number) {
  const span = max - min || 1, raw = span / 4, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((x) => x >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.floor(min / step) * step; v <= max + step * 0.01; v += step) out.push(Math.round(v));
  return out;
}

const money = (v: number) => (v < 0 ? `${inr(-v)} short` : `${inr(v)} in hand`);

/** 14-day projected money in hand: likely line, P10–P90 range, ₹0 line, big payments, tap a day for detail. */
export function ForecastChart({ days, shortDate }: { days: Day[]; shortDate?: string | null }) {
  const [w, setW] = useState(320);
  const si = shortDate ? days.findIndex((d) => d.date === shortDate) : -1;
  const [sel, setSel] = useState<number | null>(null);
  if (!days.length) return null;
  const h = 200, padL = 40, padR = 8, padT = 10, padB = 24;
  const t = ticks(Math.min(0, ...days.map((d) => d.balance_p10)), Math.max(...days.map((d) => d.balance_p90)));
  const lo = t[0], hi = t[t.length - 1];
  const x = (i: number) => padL + (i * (w - padL - padR)) / (days.length - 1);
  const y = (v: number) => padT + ((hi - v) * (h - padT - padB)) / (hi - lo || 1);
  const band = days.map((d, i) => `${i ? 'L' : 'M'}${x(i)},${y(d.balance_p90)}`).join(' ') + ' ' +
    days.slice().reverse().map((d, j) => `L${x(days.length - 1 - j)},${y(d.balance_p10)}`).join(' ') + ' Z';
  const line = days.map((d, i) => `${i ? 'L' : 'M'}${x(i)},${y(d.balance_p50)}`).join(' ');
  const focus = sel ?? (si >= 0 ? si : null);
  const fd = focus !== null ? days[focus] : null;
  const label = (d: Day) => { const dt = new Date(d.date + 'T00:00:00'); return `${DAYS[dt.getDay()]} ${dt.getDate()} ${MON[dt.getMonth()]}`; };
  const colW = (w - padL - padR) / Math.max(1, days.length - 1);

  return (
    <View onLayout={(e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width)}>
      <Svg width={w} height={h}>
        {t.map((v) => (
          <G key={v}>
            <Line x1={padL} x2={w - padR} y1={y(v)} y2={y(v)} stroke={v === 0 ? C.danger : '#E6ECF2'} strokeWidth={1} strokeDasharray={v === 0 ? '4 4' : undefined} />
            <SvgText x={padL - 6} y={y(v) + 3.5} fontSize={10} fill={v === 0 ? C.danger : C.muted} textAnchor="end" fontFamily={FONT}>{short(v)}</SvgText>
          </G>
        ))}
        {lo < 0 && <Rect x={padL} y={y(0)} width={w - padL - padR} height={y(lo) - y(0)} fill={C.dangerBg} opacity={0.55} />}
        <Path d={band} fill={C.blue} opacity={0.18} />
        <Path d={line} stroke={C.navy} strokeWidth={2} fill="none" strokeLinejoin="round" />
        {days.map((d, i) => (d.outflow > 12000 ? <Rect key={'o' + i} x={x(i) - 4} y={h - padB - 6} width={8} height={4} rx={2} fill={C.warn} /> : null))}
        {focus !== null && fd ? (
          <>
            <Line x1={x(focus)} x2={x(focus)} y1={padT} y2={h - padB} stroke={focus === si ? C.danger : '#9AA5B4'} strokeWidth={1} />
            <Circle cx={x(focus)} cy={y(fd.balance_p50)} r={5} fill={fd.balance_p50 < 0 ? C.danger : C.navy} stroke={C.white} strokeWidth={2} />
          </>
        ) : null}
        {days.map((d, i) => (i === 0 || i === si || (i % 3 === 0 && (si < 0 || Math.abs(i - si) > 1)) ? (
          <SvgText key={d.date} x={Math.min(Math.max(x(i), padL + 10), w - padR - 12)} y={h - 6} fontSize={10} fontFamily={FONT}
            fill={i === si ? C.danger : C.muted} textAnchor="middle" fontWeight={i === si || i === 0 ? '600' : 'normal'}>
            {i === 0 ? 'Today' : label(d).split(' ').slice(0, 2).join(' ')}
          </SvgText>
        ) : null))}
      </Svg>
      {/* tap targets: one column per day (plain Pressables work the same on iOS, Android and web) */}
      <View style={{ position: 'absolute', left: padL - colW / 2, top: 0, height: h, width: w - padL - padR + colW, flexDirection: 'row' }}>
        {days.map((d, i) => <Pressable key={'hit' + i} accessibilityLabel={`Show ${label(d)}`} onPress={() => setSel(i)} style={{ flex: 1 }} />)}
      </View>

      {fd ? (
        <View style={{ marginTop: 6, padding: 10, borderRadius: 10, backgroundColor: fd.balance_p50 < 0 ? C.dangerBg : C.bg }}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={{ fontWeight: '700', color: C.text }}>{label(fd)}</Text>
            <Text style={{ fontWeight: '800', color: fd.balance_p50 < 0 ? C.danger : C.text }}>{fd.balance_p50 < 0 ? `${inr(-fd.balance_p50)} short` : `${inr(fd.balance_p50)} in hand`}</Text>
          </View>
          <Text style={{ fontSize: 12, color: C.muted, marginTop: 2 }}>
            Bad day: {money(fd.balance_p10)} · good day: {money(fd.balance_p90)}{fd.outflow > 0 ? ` · payments due ${inr(fd.outflow)}` : ''}
          </Text>
        </View>
      ) : (
        <Text style={{ fontSize: 12, color: C.muted, marginTop: 6 }}>Tap any day to see the amount.</Text>
      )}

      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 14, marginTop: 8 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}><View style={{ width: 16, height: 2, backgroundColor: C.navy }} /><Text style={{ fontSize: 11, color: C.muted }}>Likely</Text></View>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}><View style={{ width: 14, height: 10, backgroundColor: C.blue, opacity: 0.25, borderRadius: 2 }} /><Text style={{ fontSize: 11, color: C.muted }}>Good to bad day</Text></View>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}><View style={{ width: 8, height: 4, backgroundColor: C.warn, borderRadius: 2 }} /><Text style={{ fontSize: 11, color: C.muted }}>Big payment</Text></View>
      </View>
    </View>
  );
}

export function MiniBars({ values, color = C.blue, height = 40 }: { values: number[]; color?: string; height?: number }) {
  const [w, setW] = useState(200);
  const max = Math.max(...values, 1);
  const bw = w / values.length;
  return (
    <View onLayout={(e) => setW(e.nativeEvent.layout.width)}>
      <Svg width={w} height={height}>
        {values.map((v, i) => <Rect key={i} x={i * bw + 1} y={height - (v / max) * height} width={bw - 2} height={(v / max) * height} rx={2} fill={color} opacity={i === values.length - 1 ? 1 : 0.55} />)}
      </Svg>
    </View>
  );
}

export const fmt = inr;
