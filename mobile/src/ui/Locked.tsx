import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React from 'react';
import { Text, View } from 'react-native';
import { Key } from '../lib/i18n';
import { C, R, shadow } from '../lib/theme';
import { Btn } from './kit';
import { useT } from './Suniye';

/** Shown on Munimji-only screens until the merchant activates it. Nothing here uses their bank or cash data. */
export function Locked({ k, icon = 'lock-closed' }: { k: Key; icon?: any }) {
  const { t } = useT();
  return (
    <View style={[{ backgroundColor: C.white, borderRadius: R.md, padding: 18, marginTop: 4 }, shadow]}>
      <View style={{ width: 56, height: 56, borderRadius: 18, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center' }}>
        <Ionicons name={icon} size={28} color={C.navy} />
      </View>
      <Text style={{ fontSize: 20, fontWeight: '900', color: C.text, marginTop: 12 }}>{t('lock_title')}</Text>
      <Text style={{ color: C.muted, marginTop: 4, lineHeight: 20, fontSize: 15 }}>{t(k)}</Text>
      {(['lock_p1', 'lock_p2', 'lock_p3'] as Key[]).map((p) => (
        <View key={p} style={{ flexDirection: 'row', gap: 8, marginTop: 10, alignItems: 'flex-start' }}>
          <Ionicons name="checkmark-circle" size={18} color={C.success} style={{ marginTop: 1 }} />
          <Text style={{ flex: 1, color: C.text, lineHeight: 20 }}>{t(p)}</Text>
        </View>
      ))}
      <Btn title={t('activate')} icon="sparkles" style={{ marginTop: 16 }} onPress={() => router.push('/onboard')} />
      <Text style={{ fontSize: 11, color: C.muted, marginTop: 10, textAlign: 'center' }}>{t('paytm_today')}</Text>
    </View>
  );
}
