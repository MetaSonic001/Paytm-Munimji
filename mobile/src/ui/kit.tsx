import { Ionicons } from '@expo/vector-icons';
import React, { useEffect, useRef } from 'react';
import { ActivityIndicator, Animated, Pressable, StyleSheet, Text, View, ViewStyle } from 'react-native';
import { C, R, shadow } from '../lib/theme';

export function PaytmWordmark({ size = 22, light = false }: { size?: number; light?: boolean }) {
  return (
    <Text style={{ fontSize: size, fontWeight: '900', letterSpacing: -0.5 }}>
      <Text style={{ color: light ? C.white : C.navy }}>pay</Text>
      <Text style={{ color: C.blue }}>tm</Text>
    </Text>
  );
}

export function Card({ children, style, tone }: { children: React.ReactNode; style?: ViewStyle; tone?: 'danger' | 'warn' | 'success' | 'tint' }) {
  const bg = tone === 'danger' ? C.dangerBg : tone === 'warn' ? C.warnBg : tone === 'success' ? C.successBg : tone === 'tint' ? C.tint : C.surface;
  return <View style={[s.card, { backgroundColor: bg }, style]}>{children}</View>;
}

export function H({ children, style }: { children: React.ReactNode; style?: any }) {
  return <Text style={[s.h, style]}>{children}</Text>;
}
export function Sub({ children, style }: { children: React.ReactNode; style?: any }) {
  return <Text style={[s.sub, style]}>{children}</Text>;
}

export function Btn({ title, onPress, kind = 'primary', icon, loading, disabled, style }: {
  title: string; onPress?: () => void; kind?: 'primary' | 'secondary' | 'ghost' | 'danger'; icon?: any; loading?: boolean; disabled?: boolean; style?: ViewStyle;
}) {
  const bg = kind === 'primary' ? C.blue : kind === 'danger' ? C.danger : kind === 'secondary' ? C.navy : 'transparent';
  const fg = kind === 'ghost' ? C.navy : C.white;
  return (
    <Pressable onPress={onPress} disabled={disabled || loading}
      style={({ pressed }) => [s.btn, { backgroundColor: bg, opacity: disabled ? 0.5 : pressed ? 0.85 : 1, borderWidth: kind === 'ghost' ? 1.5 : 0 }, style]}>
      {loading ? <ActivityIndicator color={fg} /> : (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
          {icon ? <Ionicons name={icon} size={18} color={fg} /> : null}
          <Text style={[s.btnText, { color: fg }]}>{title}</Text>
        </View>
      )}
    </Pressable>
  );
}

export function Pill({ text, tone = 'info', icon }: { text: string; tone?: 'info' | 'success' | 'danger' | 'warn' | 'navy'; icon?: any }) {
  const map = { info: [C.tint, C.navy], success: [C.successBg, C.success], danger: [C.dangerBg, C.danger], warn: [C.warnBg, '#9A6200'], navy: ['rgba(255,255,255,0.16)', C.white] } as const;
  const [bg, fg] = map[tone];
  return (
    <View style={[s.pill, { backgroundColor: bg }]}>
      {icon ? <Ionicons name={icon} size={12} color={fg} /> : null}
      <Text style={{ color: fg, fontSize: 12, fontWeight: '700' }}>{text}</Text>
    </View>
  );
}

export function CoverageMeter({ value, animateFrom }: { value: number; animateFrom?: number }) {
  const a = useRef(new Animated.Value(animateFrom ?? value)).current;
  useEffect(() => { Animated.timing(a, { toValue: value, duration: 1200, useNativeDriver: false }).start(); }, [value]);
  const width = a.interpolate({ inputRange: [0, 1], outputRange: ['0%', '100%'] });
  const color = value >= 0.85 ? C.success : value >= 0.6 ? C.blue : C.warn;
  return (
    <View>
      <View style={s.meterBg}><Animated.View style={[s.meterFill, { width, backgroundColor: color }]} /></View>
    </View>
  );
}

export function Toast({ title, body, tone = 'success' }: { title: string; body?: string; tone?: string }) {
  const y = useRef(new Animated.Value(-120)).current;
  useEffect(() => { Animated.spring(y, { toValue: 0, useNativeDriver: true }).start(); }, []);
  return (
    <Animated.View style={[s.toast, { transform: [{ translateY: y }], borderLeftColor: tone === 'success' ? C.success : C.blue }]}>
      <Ionicons name={tone === 'success' ? 'checkmark-circle' : 'information-circle'} size={26} color={tone === 'success' ? C.success : C.blue} />
      <View style={{ flex: 1 }}>
        <Text style={{ fontWeight: '800', color: C.text, fontSize: 15 }}>{title}</Text>
        {body ? <Text style={{ color: C.muted, marginTop: 2 }}>{body}</Text> : null}
      </View>
    </Animated.View>
  );
}

export function Row({ children, style }: { children: React.ReactNode; style?: ViewStyle }) {
  return <View style={[{ flexDirection: 'row', alignItems: 'center' }, style]}>{children}</View>;
}

export const s = StyleSheet.create({
  card: { borderRadius: R.md, padding: 16, ...shadow, marginBottom: 12 },
  h: { fontSize: 18, fontWeight: '800', color: C.text },
  sub: { fontSize: 13, color: C.muted, lineHeight: 18 },
  btn: { height: 48, borderRadius: 12, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 18, borderColor: C.navy },
  btnText: { fontSize: 15, fontWeight: '800' },
  pill: { flexDirection: 'row', alignItems: 'center', gap: 4, paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999, alignSelf: 'flex-start' },
  meterBg: { height: 12, borderRadius: 999, backgroundColor: C.border, overflow: 'hidden' },
  meterFill: { height: 12, borderRadius: 999 },
  toast: { position: 'absolute', top: 54, left: 12, right: 12, backgroundColor: C.white, borderRadius: 14, padding: 14, flexDirection: 'row', gap: 10, alignItems: 'center', borderLeftWidth: 5, ...shadow, elevation: 12, zIndex: 100 },
});
