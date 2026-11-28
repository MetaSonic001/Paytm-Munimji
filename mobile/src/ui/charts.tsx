/**
 * Mobile chart kit (react-native-svg, no extra dependencies). Same rules as the web console charts:
 * thin marks, 4px rounded data ends on the baseline, 2px gaps between stacked segments, recessive grid,
 * one y-axis, values in text ink (never series colour), tap a mark to read its value.
 */
import React, { useEffect, useState } from 'react';
import { LayoutChangeEvent, Platform, Pressable, Text, View } from 'react-native';
import Svg, { Defs, G, Line, LinearGradient, Path, Rect, Stop, Text as SvgText } from 'react-native-svg';
import { dayL, Key, weekdayName } from '../lib/i18n';
import { C, inr, SERIES } from '../lib/theme';
import { useT } from './Suniye';

export const FONT = Platform.select({ web: 'system-ui, -apple-system, Segoe UI, sans-serif', default: undefined });
export type Channel = keyof typeof SERIES;
export type SalesDay = { date: string; paytm: number; other: number | null; cash: number | null; total: number; partial?: boolean };

export function niceTicks(min: number, max: number, n = 3) {
  const span = max - min || 1, raw = span / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((x) => x >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.floor(min / step) * step; v <= max + step * 0.01; v += step) out.push(Math.round(v));
  if (out[out.length - 1] < max) out.push(out[out.length - 1] + Math.round(step));
  return out;
}

function useWidth(initial = 320): [number, (e: LayoutChangeEvent) => void] {
  const [w, setW] = useState(initial);
  return [w, (e) => setW(Math.round(e.nativeEvent.layout.width))];
}

/** Rounded-top bar path anchored to the baseline (only the data end is rounded). */
function topRounded(x: number, y: number, w: number, h: number, r = 4) {
  const rr = Math.min(r, w / 2, h);
  return `M${x},${y + h} L${x},${y + rr} Q${x},${y} ${x + rr},${y} L${x + w - rr},${y} Q${x + w},${y} ${x + w},${y + rr} L${x + w},${y + h} Z`;
}

export function LegendRow({ items }: { items: { color: string; label: string; muted?: boolean; shape?: 'dot' | 'line' }[] }) {
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 14, marginTop: 8 }}>
      {items.map((it) => (
        <View key={it.label} style={{ flexDirection: 'row', alignItems: 'center', gap: 6, opacity: it.muted ? 0.55 : 1 }}>
          <View style={it.shape === 'line' ? { width: 14, height: 2, backgroundColor: it.color } : { width: 10, height: 10, borderRadius: 3, backgroundColor: it.color }} />
          <Text style={{ fontSize: 11, color: C.muted }}>{it.label}</Text>
        </View>
      ))}
    </View>
  );
}

/** Daily sales, stacked by channel (only channels the merchant shared). Tap a day to read it. */
export function SalesColumns({ data, height = 170 }: { data: SalesDay[]; height?: number }) {
  const [w, onLayout] = useWidth();
  const [sel, setSel] = useState<number | null>(null);
  useEffect(() => { setSel(null); }, [data.length]);   // new period -> start from the latest day again
  const { t: tt, lang } = useT();
  if (!data.length) return null;
  const chans: Channel[] = (['paytm', 'other', 'cash'] as Channel[]).filter((c) => data.some((d) => d[c] !== null));
  const padL = 50, padR = 4, padT = 8, padB = 20;
  const t = niceTicks(0, Math.max(...data.map((d) => d.total), 1));
  const hi = t[t.length - 1];
  const iw = w - padL - padR, slot = iw / data.length, bw = Math.max(2, Math.min(18, slot * 0.68));
  const y = (v: number) => padT + (1 - v / hi) * (height - padT - padB);
  // A bar tapped in the 90-day view may not exist after switching to 7/30 days: fall back to the latest day.
  const focus = sel !== null && sel < data.length ? sel : data.length - 1;
  const fd = data[focus];
  const every = Math.ceil(data.length / 5);

  return (
    <View onLayout={onLayout}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: 6 }}>
        <View>
          <Text style={{ fontSize: 12, color: C.muted }}>{fd.partial ? `${tt('live_today')} · ${tt('live')}` : dayL(fd.date, lang)}{sel === null && !fd.partial ? ` · ${tt('latest')}` : ''}</Text>
          <Text style={{ fontSize: 20, fontWeight: '900', color: C.text }}>{inr(fd.total)}</Text>
        </View>
        <View style={{ alignItems: 'flex-end' }}>
          {chans.map((c) => (
            <View key={c} style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
              <View style={{ width: 8, height: 8, borderRadius: 2, backgroundColor: SERIES[c] }} />
              <Text style={{ fontSize: 12, color: C.text }}>{inr(fd[c] as number)}</Text>
            </View>
          ))}
        </View>
      </View>
      <Svg width={w} height={height}>
        {t.map((v) => (
          <G key={v}>
            <Line x1={padL} x2={w - padR} y1={y(v)} y2={y(v)} stroke={v === 0 ? '#CBD5E1' : '#EDF1F5'} strokeWidth={1} />
            <SvgText x={padL - 6} y={y(v) + 3.5} fontSize={10} fill={C.muted} textAnchor="end" fontFamily={FONT}>{inr(v)}</SvgText>
          </G>
        ))}
        {data.map((d, i) => {
          const x = padL + i * slot + (slot - bw) / 2;
          let base = d.total, top = chans.filter((c) => (d[c] || 0) > 0).slice(-1)[0];
          const dim = sel !== null && i !== focus;
          return (
            <G key={d.date} opacity={dim ? 0.35 : d.partial ? 0.55 : 1}>
              {chans.slice().reverse().map((c) => {
                const v = d[c] || 0;
                if (v <= 0) return null;
                const y0 = y(base), hgt = y(base - v) - y0;
                base -= v;
                const gap = c === chans[0] ? 0 : Math.min(1.5, hgt / 3);   // 2px surface gap between stacked segments
                return c === top
                  ? <Path key={c} d={topRounded(x, y0, bw, Math.max(0, hgt - gap), bw > 6 ? 3 : 1)} fill={SERIES[c]} />
                  : <Rect key={c} x={x} y={y0} width={bw} height={Math.max(0, hgt - gap)} fill={SERIES[c]} />;
              })}
            </G>
          );
        })}
        {data.map((d, i) => (i % every === (data.length - 1) % every ? (
          <SvgText key={'x' + d.date} x={i === data.length - 1 ? w - padR : padL + i * slot + slot / 2} y={height - 5} fontSize={10} fill={i === focus ? C.text : C.muted}
            textAnchor={i === data.length - 1 ? 'end' : 'middle'} fontFamily={FONT}>{d.partial ? tt('aaj') : dayL(d.date, lang, false)}</SvgText>
        ) : null))}
      </Svg>
      <View style={{ position: 'absolute', left: padL, right: padR, bottom: 0, height, flexDirection: 'row' }}>
        {data.map((d, i) => <Pressable key={'h' + d.date} accessibilityLabel={dayL(d.date, lang)} onPress={() => setSel(i === sel ? null : i)} style={{ flex: 1 }} />)}
      </View>
      <LegendRow items={chans.map((c) => ({ color: SERIES[c], label: tt(('s_' + c) as Key) }))} />
    </View>
  );
}

/** Average sales per weekday; the best day in navy, the rest light. */
export function WeekdayBars({ data, height = 120 }: { data: { day: string; avg: number }[]; height?: number }) {
  const [w, onLayout] = useWidth();
  const { lang } = useT();
  const max = Math.max(...data.map((d) => d.avg), 1);
  const best = data.reduce((b, d, i) => (d.avg > data[b].avg ? i : b), 0);
  const slot = w / data.length, bw = Math.min(28, slot * 0.6), top = 16, bottom = 18;
  return (
    <View onLayout={onLayout}>
      <Svg width={w} height={height}>
        {data.map((d, i) => {
          const h = ((height - top - bottom) * d.avg) / max, x = i * slot + (slot - bw) / 2, yy = height - bottom - h;
          return (
            <G key={d.day}>
              <Path d={topRounded(x, yy, bw, h)} fill={i === best ? C.navy : '#C9D8EA'} />
              {i === best ? <SvgText x={x + bw / 2} y={yy - 4} fontSize={10} fontWeight="700" fill={C.text} textAnchor="middle" fontFamily={FONT}>{inr(d.avg)}</SvgText> : null}
              <SvgText x={x + bw / 2} y={height - 4} fontSize={11} fill={i === best ? C.text : C.muted} fontWeight={i === best ? '700' : 'normal'} textAnchor="middle" fontFamily={FONT}>{weekdayName(d.day, lang, true)}</SvgText>
            </G>
          );
        })}
      </Svg>
    </View>
  );
}

/** 100% bar of where the money came from; hidden channels listed as not shared yet. */
export function MixBar({ mix }: { mix: Record<Channel, number | null> }) {
  const { t } = useT();
  const shown = (Object.keys(SERIES) as Channel[]).filter((c) => mix[c] !== null && (mix[c] as number) > 0);
  const total = shown.reduce((a, c) => a + (mix[c] as number), 0) || 1;
  return (
    <View>
      <View style={{ flexDirection: 'row', height: 14, borderRadius: 7, overflow: 'hidden', gap: 2, backgroundColor: C.white }}>
        {shown.map((c) => <View key={c} style={{ flex: (mix[c] as number) / total, backgroundColor: SERIES[c] }} />)}
      </View>
      {(Object.keys(SERIES) as Channel[]).map((c) => (
        <View key={c} style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 10 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <View style={{ width: 10, height: 10, borderRadius: 3, backgroundColor: mix[c] === null ? '#D5DEE8' : SERIES[c] }} />
            <Text style={{ color: mix[c] === null ? C.muted : C.text }}>{t(('s_' + c) as Key)}</Text>
          </View>
          {mix[c] === null
            ? <Text style={{ color: C.muted, fontSize: 12 }}>{c === 'cash' ? t('tell_voice') : t('link_bank')}</Text>
            : <Text style={{ color: C.text, fontWeight: '700' }}>{inr(mix[c] as number)} <Text style={{ color: C.muted, fontWeight: '400' }}>· {Math.round(((mix[c] as number) / total) * 100)}%</Text></Text>}
        </View>
      ))}
    </View>
  );
}

/** Small trend line with a soft area, for headers and tiles. */
export function Sparkline({ values, color = C.white, width, height = 36, fill = true }: { values: number[]; color?: string; width?: number; height?: number; fill?: boolean }) {
  const [w0, onLayout] = useWidth(120);
  const w = width ?? w0;
  if (values.length < 2) return <View style={{ height }} onLayout={onLayout} />;
  const max = Math.max(...values), min = Math.min(...values), span = max - min || 1;
  const pts = values.map((v, i) => [(i * (w - 4)) / (values.length - 1) + 2, 3 + (1 - (v - min) / span) * (height - 6)]);
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  const id = 'sp' + color.replace('#', '');
  return (
    <View onLayout={width ? undefined : onLayout} style={{ width: width ?? '100%' }}>
      <Svg width={w} height={height}>
        <Defs><LinearGradient id={id} x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={color} stopOpacity={0.28} /><Stop offset="1" stopColor={color} stopOpacity={0} /></LinearGradient></Defs>
        {fill ? <Path d={`${line} L${pts[pts.length - 1][0]},${height} L${pts[0][0]},${height} Z`} fill={`url(#${id})`} /> : null}
        <Path d={line} stroke={color} strokeWidth={2} fill="none" strokeLinejoin="round" strokeLinecap="round" />
      </Svg>
    </View>
  );
}

/** ▲ 12% / ▼ 4% change chip. `inverse` for numbers where down is good. */
export function Delta({ pct, light, suffix }: { pct: number | null | undefined; light?: boolean; suffix?: string }) {
  if (pct === null || pct === undefined) return null;
  const up = pct >= 0;
  const fg = light ? (up ? '#8EF0B9' : '#FFB4B4') : up ? C.success : C.danger;
  const bg = light ? 'rgba(255,255,255,0.12)' : up ? C.successBg : C.dangerBg;
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', backgroundColor: bg, borderRadius: 999, paddingHorizontal: 8, paddingVertical: 2, alignSelf: 'flex-start' }}>
      <Text style={{ color: fg, fontWeight: '800', fontSize: 12 }}>{up ? '▲' : '▼'} {Math.abs(Math.round(pct))}%{suffix ? ` ${suffix}` : ''}</Text>
    </View>
  );
}
