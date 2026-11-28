import React, { useState } from 'react';
import { LayoutChangeEvent, Text, View } from 'react-native';
import Svg, { Circle, Line, Path, Rect, Text as SvgText } from 'react-native-svg';
import { Day } from '../lib/api';
import { C, inr } from '../lib/theme';

/** 14-day projected money-in-hand: P10–P90 band, P50 line, zero line, shortfall day marked. */
export function ForecastChart({ days, shortDate }: { days: Day[]; shortDate?: string | null }) {
  const [w, setW] = useState(320);
  const h = 190, padL = 6, padR = 6, padT = 14, padB = 28;
  if (!days.length) return null;
  const vals = days.flatMap((d) => [d.balance_p10, d.balance_p90, 0]);
  const min = Math.min(...vals), max = Math.max(...vals);
  const span = max - min || 1;
  const x = (i: number) => padL + (i * (w - padL - padR)) / (days.length - 1);
  const y = (v: number) => padT + ((max - v) * (h - padT - padB)) / span;
  const band = days.map((d, i) => `${i ? 'L' : 'M'}${x(i)},${y(d.balance_p90)}`).join(' ') + ' ' +
    days.slice().reverse().map((d, j) => `L${x(days.length - 1 - j)},${y(d.balance_p10)}`).join(' ') + ' Z';
  const line = days.map((d, i) => `${i ? 'L' : 'M'}${x(i)},${y(d.balance_p50)}`).join(' ');
  const zeroY = y(0);
  const si = shortDate ? days.findIndex((d) => d.date === shortDate) : -1;
  return (
    <View onLayout={(e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width)}>
      <Svg width={w} height={h}>
        {min < 0 && <Rect x={0} y={zeroY} width={w} height={h - padB - zeroY} fill={C.dangerBg} opacity={0.7} />}
        <Path d={band} fill={C.blue} opacity={0.16} />
        <Line x1={0} x2={w} y1={zeroY} y2={zeroY} stroke={C.danger} strokeDasharray="4 4" strokeWidth={1} />
        <SvgText x={w - 4} y={zeroY - 4} fontSize={10} fill={C.danger} textAnchor="end">₹0</SvgText>
        <Path d={line} stroke={C.navy} strokeWidth={2.5} fill="none" />
        {days.map((d, i) => (d.outflow > 12000 ? <Rect key={i} x={x(i) - 3} y={h - padB - 4} width={6} height={4} fill={C.warn} rx={1} /> : null))}
        {si >= 0 && (
          <>
            <Line x1={x(si)} x2={x(si)} y1={padT} y2={h - padB} stroke={C.danger} strokeWidth={1} />
            <Circle cx={x(si)} cy={y(days[si].balance_p50)} r={6} fill={C.danger} stroke={C.white} strokeWidth={2} />
          </>
        )}
        {days.map((d, i) => (i % 2 === 0 || i === si ? (
          <SvgText key={d.date} x={x(i)} y={h - 8} fontSize={10} fill={i === si ? C.danger : C.muted} textAnchor={i === 0 ? "start" : i === days.length - 1 ? "end" : "middle"} fontWeight={i === si ? 'bold' : 'normal'}>
            {d.weekday.slice(0, 2)} {Number(d.date.slice(8))}
          </SvgText>
        ) : null))}
      </Svg>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 2 }}>
        <Text style={{ fontSize: 11, color: C.muted }}>▬ likely balance  ░ range (P10–P90)</Text>
        <Text style={{ fontSize: 11, color: C.muted }}>▪ big payment</Text>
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
