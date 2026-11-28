import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useStore } from '../lib/store';
import { C } from '../lib/theme';
import { Sub } from '../ui/kit';
import { SuniyeButton, Title, useT } from '../ui/Suniye';
import { SuggestionCard } from '../ui/Suggestion';

/** Munimji ki salah: every tip Munimji has today, each with its reason and one action. */
export default function Salah() {
  const insets = useSafeAreaInsets();
  const { insights } = useStore();
  const { t } = useT();
  const go = (route: string) => { router.back(); setTimeout(() => router.navigate(route as any), 60); };
  const list = insights?.suggestions ?? [];
  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 14, paddingBottom: 200 }}>
      <Title k="salah_title" sub={t('s_sub', { n: list.length })}
        right={<View style={{ flexDirection: 'row', gap: 10, alignItems: 'center' }}>
          <SuniyeButton screen="salah" />
          <Pressable onPress={() => router.back()} hitSlop={10}><Ionicons name="close" size={28} color={C.muted} /></Pressable>
        </View>} />
      <View style={{ height: 14 }} />
      {list.map((s) => <SuggestionCard key={s.id} s={s} onAction={go} />)}
      {!list.length ? <Sub>{t('s_none')}</Sub> : null}
      <View style={{ flexDirection: 'row', gap: 8, backgroundColor: C.tint, borderRadius: 10, padding: 12, marginTop: 6 }}>
        <Ionicons name="calculator" size={16} color={C.navy} />
        <Text style={{ flex: 1, fontSize: 12, color: C.navy, lineHeight: 18 }}>{t('s_note')}</Text>
      </View>
    </ScrollView>
  );
}
