import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React, { useEffect, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../lib/api';
import { useStore } from '../lib/store';
import { C } from '../lib/theme';
import { Btn, Card, Row, Sub } from '../ui/kit';
import { DEFAULT_SB, SbPrefs, SoundboxPrefsForm } from '../ui/SoundboxPrefs';

/** Soundbox & privacy settings: change the onboarding choices, or let Munimji speak for 30 min when the shop is empty. */
export default function Privacy() {
  const insets = useSafeAreaInsets();
  const { prefs, refresh, setToast } = useStore();
  const [v, setV] = useState<SbPrefs>(DEFAULT_SB);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (prefs) setV({ soundbox: !!prefs.channels?.soundbox, preset: prefs.soundbox?.preset ?? 'shop_closed',
      answers: prefs.soundbox?.answers ?? 'phone', payment_updates: prefs.soundbox?.payment_updates ?? 'amount_only' });
  }, [prefs]);

  const save = async () => {
    setBusy(true);
    try { await api.setPrefs(v); await refresh(); setToast({ title: 'Saved', body: 'Soundbox settings updated', tone: 'success' }); router.back(); }
    finally { setBusy(false); }
  };
  const speakNow = async () => {
    await api.speakNow(30); await refresh();
    setToast({ title: 'Munimji can speak for 30 minutes', body: 'Use this when no customers are around', tone: 'info' });
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 20, paddingTop: insets.top + 16, paddingBottom: 40 }}>
      <Row style={{ justifyContent: 'space-between', marginBottom: 8 }}>
        <Text style={{ fontSize: 24, fontWeight: '900', color: C.navy }}>Soundbox & privacy</Text>
        <Pressable onPress={() => router.back()}><Ionicons name="close" size={26} color={C.muted} /></Pressable>
      </Row>
      {prefs ? (
        <Card tone={prefs.talking_now ? 'success' : 'tint'}>
          <Row style={{ gap: 8 }}>
            <Ionicons name={!prefs.soundbox_on ? 'phone-portrait' : prefs.talking_now ? 'volume-high' : 'lock-closed'} size={20} color={C.navy} />
            <Text style={{ flex: 1, fontWeight: '800', color: C.text }}>{prefs.summary}</Text>
          </Row>
          {prefs.soundbox_on && !prefs.talking_now ? (
            <Btn title="Shop is empty · Speak now (30 min)" icon="volume-high" kind="secondary" style={{ marginTop: 10 }} onPress={speakNow} />
          ) : null}
        </Card>
      ) : null}
      <View style={{ marginTop: 6 }}><SoundboxPrefsForm value={v} onChange={setV} /></View>
      <Btn title="Save" icon="checkmark" loading={busy} onPress={save} style={{ marginTop: 16 }} />
      <Sub style={{ textAlign: 'center', marginTop: 10, fontSize: 11 }}>The normal Paytm "₹X received" announcement is not affected.</Sub>
    </ScrollView>
  );
}
