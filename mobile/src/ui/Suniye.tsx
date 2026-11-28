import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { api } from '../lib/api';
import { en, Key, LANGS, tr } from '../lib/i18n';
import { playUrl, stopAudio } from '../lib/speaker';
import { useStore } from '../lib/store';
import { C, shadow } from '../lib/theme';

/** t('key') in the merchant's language. */
export function useT() {
  const { lang, setLang } = useStore();
  return { lang, setLang, t: (k: Key, v?: Record<string, string | number>) => tr(lang, k, v) };
}

/** Read the current screen aloud. The words come from /api/explain (fixed templates over the screen's own numbers). */
export function useSuniye() {
  const { lang, setNarration } = useStore();
  return async (screen: string, extra: Record<string, string | number> = {}) => {
    setNarration({ text: tr(lang, 'munimji_says') + '…', loading: true });
    try {
      const r = await api.explain(screen, lang, extra);
      setNarration({ text: r.text, sub: lang !== 'en' ? r.text_en : undefined });
      await playUrl(r.audio_url);
    } catch (e: any) {
      setNarration({ text: e?.message || 'Munimji is not reachable' });
    }
  };
}

/** Big, obvious "Suniye" button: speaker icon + word, for merchants who prefer listening to reading. */
export function SuniyeButton({ screen, extra, light, small }: { screen: string; extra?: Record<string, string | number>; light?: boolean; small?: boolean }) {
  const { t } = useT();
  const speak = useSuniye();
  return (
    <Pressable onPress={() => speak(screen, extra)} accessibilityRole="button" accessibilityLabel={`${t('listen')}: ${screen}`} hitSlop={6}
      style={({ pressed }) => ({ flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start',
        backgroundColor: light ? 'rgba(255,255,255,0.16)' : C.blue, borderRadius: 999,
        paddingHorizontal: small ? 10 : 14, paddingVertical: small ? 5 : 8, opacity: pressed ? 0.8 : 1 })}>
      <Ionicons name="volume-high" size={small ? 15 : 18} color={C.white} />
      <Text style={{ color: C.white, fontWeight: '800', fontSize: small ? 12 : 14 }}>{t('listen')}</Text>
    </Pressable>
  );
}

/** Shows what Munimji is saying (helps people who can't hear well, and judges), above the tab bar. */
export function NarrationHost() {
  const { narration, setNarration, lang } = useStore();
  if (!narration) return null;
  return (
    <View style={[{ position: 'absolute', left: 10, right: 10, bottom: 84, backgroundColor: C.navy, borderRadius: 16, padding: 14, zIndex: 90, elevation: 12 }, shadow]}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 6 }}>
        {narration.loading ? <ActivityIndicator color={C.white} size="small" /> : <Ionicons name="volume-high" size={18} color="#7FDBFF" />}
        <Text style={{ color: '#7FDBFF', fontWeight: '800', flex: 1 }}>{tr(lang, 'munimji_says')}</Text>
        <Pressable onPress={() => { stopAudio(); setNarration(null); }} hitSlop={10} accessibilityLabel={tr(lang, 'stop')}>
          <Ionicons name="close-circle" size={24} color="#BFE9FB" />
        </Pressable>
      </View>
      <Text style={{ color: C.white, fontSize: 16, lineHeight: 24 }}>{narration.text}</Text>
      {narration.sub ? <Text style={{ color: '#9FC3E6', fontSize: 12, marginTop: 6, lineHeight: 17 }}>{narration.sub}</Text> : null}
    </View>
  );
}

/** Screen title in the merchant's language, with the English underneath in small type. */
export function Title({ k, v, sub, right, light }: { k: Key; v?: Record<string, string | number>; sub?: string; right?: React.ReactNode; light?: boolean }) {
  const { lang, t } = useT();
  return (
    <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
      <View style={{ flex: 1 }}>
        <Text style={{ fontSize: 24, fontWeight: '900', color: light ? C.white : C.navy }}>{t(k, v)}</Text>
        {lang !== 'en' ? <Text style={{ fontSize: 11, color: light ? '#9FC3E6' : C.muted, marginTop: -2 }}>{en(k, v)}</Text> : null}
        {sub ? <Text style={{ fontSize: 13, color: light ? '#BFE9FB' : C.muted, marginTop: 2 }}>{sub}</Text> : null}
      </View>
      {right}
    </View>
  );
}

/** Card heading in the merchant's language + small English. */
export function HeadL({ k, v, vEn, style }: { k: Key; v?: Record<string, string | number>; vEn?: Record<string, string | number>; style?: any }) {
  const { lang, t } = useT();
  return (
    <View style={style}>
      <Text style={{ fontSize: 18, fontWeight: '800', color: C.text }}>{t(k, v)}</Text>
      {lang !== 'en' ? <Text style={{ fontSize: 11, color: C.muted }}>{en(k, vEn ?? v)}</Text> : null}
    </View>
  );
}

/** हिंदी · मराठी · English switch. */
export function LangSwitch({ light }: { light?: boolean }) {
  const { lang, setLang } = useT();
  return (
    <View style={{ flexDirection: 'row', backgroundColor: light ? 'rgba(255,255,255,0.12)' : '#E6EDF4', borderRadius: 999, padding: 2 }}>
      {LANGS.map((l) => (
        <Pressable key={l.k} onPress={() => setLang(l.k)} accessibilityLabel={l.label}
          style={{ paddingHorizontal: 9, paddingVertical: 4, borderRadius: 999, backgroundColor: lang === l.k ? C.white : 'transparent' }}>
          <Text style={{ fontSize: 12, fontWeight: '800', color: lang === l.k ? C.navy : light ? '#BFE9FB' : C.muted }}>{l.k === 'en' ? 'EN' : l.label}</Text>
        </Pressable>
      ))}
    </View>
  );
}
