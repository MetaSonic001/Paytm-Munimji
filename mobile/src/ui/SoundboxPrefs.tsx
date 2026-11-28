import { Ionicons } from '@expo/vector-icons';
import React from 'react';
import { Pressable, Switch, Text, View } from 'react-native';
import { C, R } from '../lib/theme';
import { Card, Row, Sub } from './kit';

export type SbPrefs = { soundbox: boolean; preset: 'shop_closed' | 'anytime' | 'never'; answers: 'phone' | 'aloud'; payment_updates: 'amount_only' | 'detail' };
export const DEFAULT_SB: SbPrefs = { soundbox: true, preset: 'shop_closed', answers: 'phone', payment_updates: 'amount_only' };

function Choice({ on, icon, title, sub, onPress }: { on: boolean; icon: any; title: string; sub: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={{ marginTop: 8 }}>
      <View style={{ flexDirection: 'row', gap: 12, alignItems: 'center', padding: 12, borderRadius: R.md, borderWidth: 2,
        borderColor: on ? C.blue : C.border, backgroundColor: on ? C.tint : C.white }}>
        <Ionicons name={icon} size={22} color={on ? C.navy : C.muted} />
        <View style={{ flex: 1 }}><Text style={{ fontWeight: '800', color: C.text }}>{title}</Text><Sub>{sub}</Sub></View>
        <Ionicons name={on ? 'radio-button-on' : 'radio-button-off'} size={22} color={on ? C.blue : C.muted} />
      </View>
    </Pressable>
  );
}

/** Where Munimji talks, and when the Soundbox may speak money details (never in front of customers). */
export function SoundboxPrefsForm({ value, onChange }: { value: SbPrefs; onChange: (v: SbPrefs) => void }) {
  const set = (k: keyof SbPrefs, v: any) => onChange({ ...value, [k]: v });
  return (
    <View>
      <Choice on={!value.soundbox} icon="phone-portrait" title="Sirf app mein · App only" sub="Munimji never speaks on the Soundbox" onPress={() => set('soundbox', false)} />
      <Choice on={value.soundbox} icon="volume-high" title="App + Soundbox" sub="Hear Munimji on the Soundbox, privately" onPress={() => set('soundbox', true)} />

      {value.soundbox ? (
        <>
          <Text style={{ fontWeight: '900', color: C.navy, marginTop: 20, fontSize: 16 }}>Kab bol sakta hai? · When may it speak about money?</Text>
          <Sub style={{ marginTop: 2 }}>Outside these times the Soundbox only says "message on your phone". No amounts, no names.</Sub>
          <Choice on={value.preset === 'shop_closed'} icon="moon" title="Before opening & after closing" sub="7:30–9:30 am and 9:00–10:30 pm" onPress={() => set('preset', 'shop_closed')} />
          <Choice on={value.preset === 'anytime'} icon="person" title="Anytime" sub="I'm usually alone at the counter" onPress={() => set('preset', 'anytime')} />
          <Choice on={value.preset === 'never'} icon="notifications-off" title="Never aloud" sub="Soundbox only chimes; everything on the phone" onPress={() => set('preset', 'never')} />

          <Card style={{ marginTop: 14 }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <View style={{ flex: 1, paddingRight: 10 }}>
                <Text style={{ fontWeight: '800', color: C.text }}>When I ask "Suno Munimji" during shop hours</Text>
                <Sub>{value.answers === 'aloud' ? 'Answer aloud on the Soundbox' : 'Send the answer to my phone'}</Sub>
              </View>
              <Switch value={value.answers === 'aloud'} onValueChange={(v) => set('answers', v ? 'aloud' : 'phone')} trackColor={{ true: C.blue, false: C.border }} />
            </Row>
            <View style={{ height: 1, backgroundColor: C.border, marginVertical: 12 }} />
            <Row style={{ justifyContent: 'space-between' }}>
              <View style={{ flex: 1, paddingRight: 10 }}>
                <Text style={{ fontWeight: '800', color: C.text }}>After a customer pays udhaar</Text>
                <Sub>{value.payment_updates === 'detail' ? 'Also say whose udhaar and the cash-gap update' : 'Only the usual "₹X received"; details on the phone'}</Sub>
              </View>
              <Switch value={value.payment_updates === 'detail'} onValueChange={(v) => set('payment_updates', v ? 'detail' : 'amount_only')} trackColor={{ true: C.blue, false: C.border }} />
            </Row>
          </Card>
          <View style={{ flexDirection: 'row', gap: 8, backgroundColor: C.tint, borderRadius: R.sm, padding: 10, marginTop: 4 }}>
            <Ionicons name="lock-closed" size={16} color={C.navy} />
            <Text style={{ flex: 1, fontSize: 12, color: C.navy, lineHeight: 18 }}>
              Customer names and udhaar are never spoken outside your Munimji time. When the shop is empty, tap "Speak now" on the Home screen to hear everything.
            </Text>
          </View>
        </>
      ) : null}
    </View>
  );
}
