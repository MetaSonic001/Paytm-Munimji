import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React, { useState } from 'react';
import { Pressable, ScrollView, Switch, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../lib/api';
import { useStore } from '../lib/store';
import { C, R } from '../lib/theme';
import { Btn, Card, CoverageMeter, H, Pill, Row, Sub } from '../ui/kit';
import { DEFAULT_SB, SbPrefs, SoundboxPrefsForm } from '../ui/SoundboxPrefs';

const LANGS = [['hi', 'हिंदी'], ['mr', 'मराठी'], ['en', 'English'], ['gu', 'ગુજરાતી']];

export default function Onboard() {
  const insets = useSafeAreaInsets();
  const { forecast, refresh } = useStore();
  const [step, setStep] = useState(0);
  const [lang, setLang] = useState('hi');
  const [aa, setAa] = useState(true);
  const [openT, setOpenT] = useState('08:00');
  const [closeT, setCloseT] = useState('22:00');
  const [sb, setSb] = useState<SbPrefs>(DEFAULT_SB);
  const [busy, setBusy] = useState(false);
  const [cov, setCov] = useState<{ before: number; after: number } | null>(null);

  const activate = async () => {
    setBusy(true);
    try {
      const r = await api.onboard(lang, aa, sb, { open_time: openT, close_time: closeT });
      setCov({ before: r.coverage_before, after: r.coverage_after.score });
      setStep(3); refresh();
    } finally { setBusy(false); }
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 20, paddingTop: insets.top + 16, paddingBottom: 40 }}>
      <Row style={{ justifyContent: 'space-between', marginBottom: 16 }}>
        <Text style={{ fontSize: 13, fontWeight: '800', color: C.blue }}>STEP {step + 1} OF 4</Text>
        <Pressable onPress={() => router.back()}><Ionicons name="close" size={26} color={C.muted} /></Pressable>
      </Row>

      {step === 0 && (
        <View>
          <Text style={{ fontSize: 28, fontWeight: '900', color: C.navy }}>Namaste Rahul ji 🙏</Text>
          <Text style={{ fontSize: 16, color: C.text, marginTop: 8, lineHeight: 23 }}>
            Munimji is your shop's AI accountant on the Paytm Soundbox. It watches your money every day and tells you <Text style={{ fontWeight: '800' }}>before</Text> you run short, then helps fix it.
          </Text>
          {[['eye', 'Sees all your money', 'Paytm, other UPI apps, cash, your khata'], ['trending-up', 'Forecasts 14 days', 'Festivals, salary week, rain, your bills'],
            ['flash', 'Fixes it, with your OK', 'Collect udhaar, split supplier payments, small loans last'], ['mic', 'Speaks your language', 'On the Soundbox and in the app']].map(([i, t, d]) => (
            <Row key={t} style={{ gap: 12, marginTop: 16 }}>
              <View style={{ width: 42, height: 42, borderRadius: 12, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center' }}><Ionicons name={i as any} size={20} color={C.navy} /></View>
              <View style={{ flex: 1 }}><Text style={{ fontWeight: '800', color: C.text }}>{t}</Text><Sub>{d}</Sub></View>
            </Row>
          ))}
          <H style={{ marginTop: 24, marginBottom: 10 }}>Choose language · भाषा चुनें</H>
          <Row style={{ gap: 8, flexWrap: 'wrap' }}>
            {LANGS.map(([k, l]) => (
              <Pressable key={k} onPress={() => setLang(k)} style={{ paddingHorizontal: 18, height: 44, borderRadius: 12, justifyContent: 'center',
                backgroundColor: lang === k ? C.navy : C.white, borderWidth: 1, borderColor: lang === k ? C.navy : C.border }}>
                <Text style={{ color: lang === k ? C.white : C.text, fontWeight: '800', fontSize: 16 }}>{l}</Text>
              </Pressable>
            ))}
          </Row>
          <H style={{ marginTop: 24, marginBottom: 4 }}>Dukaan kab khulti hai? · Shop hours</H>
          <Sub>Munimji talks about money on the Soundbox only before opening and after closing, and calls you only then.</Sub>
          <Row style={{ gap: 10, marginTop: 10 }}>
            <TimeStep label="Khulti hai · Opens" value={openT} onChange={setOpenT} min="05:00" max={closeT} exclMax />
            <TimeStep label="Band hoti hai · Closes" value={closeT} onChange={setCloseT} min={openT} max="23:30" exclMin />
          </Row>
          <Btn title="Aage badhein · Continue" style={{ marginTop: 28 }} onPress={() => setStep(1)} />
        </View>
      )}

      {step === 1 && (
        <View>
          <Text style={{ fontSize: 26, fontWeight: '900', color: C.navy }}>Munimji kahaan bole?</Text>
          <Sub style={{ marginTop: 6, fontSize: 14 }}>Where should Munimji talk to you? Your shop's money is private: it never talks about it in front of customers.</Sub>
          <View style={{ marginTop: 10 }}><SoundboxPrefsForm value={sb} onChange={setSb} /></View>
          <Btn title="Aage badhein · Continue" style={{ marginTop: 20 }} onPress={() => setStep(2)} />
        </View>
      )}

      {step === 2 && (
        <View>
          <Text style={{ fontSize: 26, fontWeight: '900', color: C.navy }}>What can Munimji see?</Text>
          <Sub style={{ marginTop: 6, fontSize: 14 }}>You decide. You can switch any of these off later.</Sub>
          <Card style={{ marginTop: 18 }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <View style={{ flex: 1 }}><Text style={{ fontWeight: '800', color: C.text }}>Paytm QR & Soundbox payments</Text><Sub>Already with Paytm</Sub></View>
              <Pill tone="success" icon="checkmark" text="On" />
            </Row>
          </Card>
          <Card style={{ borderWidth: 2, borderColor: aa ? C.blue : C.border }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <View style={{ flex: 1, paddingRight: 8 }}>
                <Text style={{ fontWeight: '800', color: C.text }}>Bank account via Account Aggregator</Text>
                <Sub>See PhonePe, Google Pay, card and other payments landing in your bank</Sub>
              </View>
              <Switch value={aa} onValueChange={setAa} trackColor={{ true: C.blue, false: C.border }} />
            </Row>
            <View style={{ backgroundColor: C.tint, borderRadius: R.sm, padding: 10, marginTop: 10 }}>
              <Text style={{ fontSize: 12, color: C.navy, lineHeight: 18 }}>
                RBI-regulated consent · Purpose: cash-flow forecast & offers · Data: bank statement (deposits) · Valid: 180 days · Revoke anytime
              </Text>
            </View>
          </Card>
          <Card>
            <Row style={{ justifyContent: 'space-between' }}>
              <View style={{ flex: 1 }}><Text style={{ fontWeight: '800', color: C.text }}>Cash & khata</Text><Sub>Tell Munimji by voice, or scan your notebook</Sub></View>
              <Pill tone="info" text="Next step" />
            </Row>
          </Card>
          <Btn title="Activate Munimji" icon="sparkles" loading={busy} onPress={activate} style={{ marginTop: 8 }} />
        </View>
      )}

      {step === 3 && cov && (
        <View>
          <Text style={{ fontSize: 26, fontWeight: '900', color: C.navy }}>Munimji is active ✨</Text>
          <Card style={{ marginTop: 18 }}>
            <Sub>Before: Paytm saw only its own QR</Sub>
            <Text style={{ fontSize: 34, fontWeight: '900', color: C.warn }}>{Math.round(cov.before * 100)}%</Text>
            <Sub style={{ marginTop: 10 }}>Now Munimji sees</Sub>
            <Text style={{ fontSize: 34, fontWeight: '900', color: C.blue }}>{Math.round(cov.after * 100)}%</Text>
            <View style={{ marginTop: 10 }}><CoverageMeter value={cov.after} animateFrom={cov.before} /></View>
            <Sub style={{ marginTop: 10 }}>The rest is cash: tell Munimji each evening, or scan your khata.</Sub>
          </Card>
          <H style={{ marginTop: 8 }}>Complete the picture</H>
          <Btn title="Scan supplier bill" icon="receipt" kind="secondary" style={{ marginTop: 10 }}
            onPress={() => { router.back(); router.push({ pathname: '/scan', params: { kind: 'bill' } }); }} />
          <Btn title="Scan udhaar khata" icon="document-text" kind="ghost" style={{ marginTop: 10 }}
            onPress={() => { router.back(); router.push({ pathname: '/scan', params: { kind: 'khata' } }); }} />
          <Btn title="Done" kind="ghost" style={{ marginTop: 10, borderWidth: 0 }} onPress={() => router.back()} />
        </View>
      )}
    </ScrollView>
  );
}

function addMin(t: string, m: number) {
  const [h, mm] = t.split(':').map(Number);
  const x = Math.max(0, Math.min(23 * 60 + 30, h * 60 + mm + m));
  return `${String(Math.floor(x / 60)).padStart(2, '0')}:${String(x % 60).padStart(2, '0')}`;
}
function pretty(t: string) {
  const [h, m] = t.split(':').map(Number);
  return `${((h + 11) % 12) + 1}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}
function TimeStep({ label, value, onChange, min, max, exclMin, exclMax }: { label: string; value: string; onChange: (v: string) => void; min: string; max: string; exclMin?: boolean; exclMax?: boolean }) {
  const step = (d: number) => { const v = addMin(value, d); if (v >= min && v <= max && !(exclMax && v >= max) && !(exclMin && v <= min)) onChange(v); };
  return (
    <View style={{ flex: 1, backgroundColor: C.white, borderRadius: 14, borderWidth: 1, borderColor: C.border, padding: 10, alignItems: 'center' }}>
      <Text style={{ fontSize: 12, color: C.muted, fontWeight: '700' }}>{label}</Text>
      <Row style={{ gap: 10, marginTop: 6 }}>
        <Pressable onPress={() => step(-30)} style={{ width: 36, height: 36, borderRadius: 18, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="remove" size={20} color={C.navy} /></Pressable>
        <Text style={{ fontSize: 20, fontWeight: '900', color: C.navy, minWidth: 92, textAlign: 'center' }}>{pretty(value)}</Text>
        <Pressable onPress={() => step(30)} style={{ width: 36, height: 36, borderRadius: 18, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="add" size={20} color={C.navy} /></Pressable>
      </Row>
    </View>
  );
}
