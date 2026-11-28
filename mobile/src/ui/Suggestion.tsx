import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { Pressable, Text, View } from 'react-native';
import { Suggestion } from '../lib/api';
import { ctaKey } from '../lib/i18n';
import { C, R, shadow } from '../lib/theme';
import { useT } from './Suniye';

export const TONE = {
  danger: { bg: C.dangerBg, fg: C.danger },
  warn: { bg: C.warnBg, fg: '#9A6200' },
  info: { bg: C.tint, fg: C.navy },
  success: { bg: C.successBg, fg: C.success },
};

/** One piece of Munimji's advice in the merchant's language: what, why (from the data), and one action. */
export function SuggestionCard({ s, onAction, compact }: { s: Suggestion; onAction: (route: string) => void; compact?: boolean }) {
  const { t, lang } = useT();
  const tone = TONE[s.tone] ?? TONE.info;
  const title = s.title_l?.[lang] ?? (lang === 'en' ? s.title : s.title_hi);
  const body = s.body_l?.[lang] ?? s.body;
  return (
    <Pressable onPress={() => onAction(s.cta.route)} style={({ pressed }) => [{ backgroundColor: C.white, borderRadius: R.md, padding: 14, marginBottom: 10, opacity: pressed ? 0.85 : 1 }, shadow]}>
      <View style={{ flexDirection: 'row', gap: 12, alignItems: 'flex-start' }}>
        <View style={{ width: 42, height: 42, borderRadius: 12, backgroundColor: tone.bg, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name={s.icon as any} size={22} color={tone.fg} />
        </View>
        <View style={{ flex: 1 }}>
          <Text style={{ fontWeight: '800', color: C.text, fontSize: 15 }}>{title}</Text>
          {lang !== 'en' ? <Text style={{ color: C.muted, fontSize: 11 }}>{s.title}</Text> : null}
          <Text style={{ color: C.muted, marginTop: 4, fontSize: 13, lineHeight: 19 }} numberOfLines={compact ? 2 : undefined}>{body}</Text>
          {!compact ? (
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4, marginTop: 10 }}>
              <Text style={{ color: C.blue, fontWeight: '800' }}>{t(ctaKey(s.id))}</Text>
              <Ionicons name="arrow-forward" size={14} color={C.blue} />
            </View>
          ) : null}
        </View>
        {compact ? <Ionicons name="chevron-forward" size={18} color={C.muted} style={{ marginTop: 10 }} /> : null}
      </View>
    </Pressable>
  );
}
