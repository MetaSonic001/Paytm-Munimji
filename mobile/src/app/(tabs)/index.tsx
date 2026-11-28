import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React, { useState } from 'react';
import { Alert, Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../lib/api';
import { playUrl } from '../../lib/speaker';
import { useStore } from '../../lib/store';
import { C, HI_DAY, inr, R, shadow, shortDate } from '../../lib/theme';
import { Btn, Card, CoverageMeter, H, PaytmWordmark, Pill, Row, Sub } from '../../ui/kit';

function Quick({ icon, label, sub, onPress }: { icon: any; label: string; sub: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [{ width: '48%', backgroundColor: C.white, borderRadius: R.md, padding: 14, marginBottom: 12, opacity: pressed ? 0.8 : 1 }, shadow]}>
      <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center', marginBottom: 8 }}>
        <Ionicons name={icon} size={22} color={C.navy} />
      </View>
      <Text style={{ fontWeight: '800', color: C.text }}>{label}</Text>
      <Text style={{ color: C.muted, fontSize: 12, marginTop: 2 }}>{sub}</Text>
    </Pressable>
  );
}

export default function Home() {
  const insets = useSafeAreaInsets();
  const { forecast, merchant, udhaar, activated, loading, error, refresh, payments, prefs, notes } = useStore();
  const [briefLoading, setBriefLoading] = useState(false);
  const p = merchant?.profile;
  const y = merchant?.money_map?.yesterday;
  const sf = forecast?.shortfall;
  const cov = forecast?.coverage;

  const playBriefing = async () => {
    setBriefLoading(true);
    try { const b = await api.briefing('hi'); await playUrl(b.audio_url); Alert.alert('Munimji · सुबह की जानकारी', b.text); }
    catch (e: any) { Alert.alert('Briefing', e.message); }
    finally { setBriefLoading(false); }
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} refreshControl={<RefreshControl refreshing={loading} onRefresh={refresh} />}>
      {/* Paytm-style header */}
      <View style={{ backgroundColor: C.navy, paddingTop: insets.top + 10, paddingHorizontal: 16, paddingBottom: 56 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <Row style={{ gap: 6 }}><PaytmWordmark light size={24} /><Text style={{ color: '#BFE9FB', fontWeight: '700', marginTop: 4 }}>for Business</Text></Row>
          <Pill tone="navy" icon="volume-high" text="Soundbox online" />
        </Row>
        <Text style={{ color: C.white, fontSize: 22, fontWeight: '800', marginTop: 16 }}>{p?.shop_name ?? 'Rahul General Stores'}</Text>
        <Text style={{ color: '#BFE9FB', marginTop: 2 }}>{p?.owner ?? 'Rahul Sharma'} · {p?.area ?? 'Borivali West'}, Mumbai</Text>
      </View>

      <View style={{ paddingHorizontal: 16, marginTop: -40 }}>
        {error ? (
          <Card tone="danger"><H>Server not reachable</H><Sub>{error}</Sub><Sub style={{ marginTop: 6 }}>Check EXPO_PUBLIC_API_URL in mobile/.env and that phone + laptop are on the same Wi-Fi.</Sub></Card>
        ) : null}

        {activated && forecast?.coverage?.bank_stale_hours ? (
          <Card tone="warn">
            <Row style={{ gap: 8, alignItems: 'flex-start' }}>
              <Ionicons name="cloud-offline" size={22} color="#9A6200" />
              <View style={{ flex: 1 }}>
                <H>Bank data is {forecast.coverage.bank_stale_hours} hours old</H>
                <Sub>Munimji won't guess. Refresh your bank via Account Aggregator, or confirm today's balance. Loans are paused until then.</Sub>
              </View>
            </Row>
            <Btn title="Refresh bank data" icon="refresh" kind="secondary" style={{ marginTop: 10 }} onPress={async () => { await api.aaRefresh(); refresh(); }} />
          </Card>
        ) : null}

        {!activated ? (
          <Pressable onPress={() => router.push('/onboard')}>
            <View style={[{ backgroundColor: C.white, borderRadius: R.md, padding: 18, marginBottom: 12, borderWidth: 2, borderColor: C.blue }, shadow]}>
              <Row style={{ gap: 12 }}>
                <View style={{ width: 52, height: 52, borderRadius: 16, backgroundColor: C.navy, alignItems: 'center', justifyContent: 'center' }}>
                  <Text style={{ fontSize: 26 }}>🧮</Text>
                </View>
                <View style={{ flex: 1 }}>
                  <Pill text="NEW · AI cash-flow manager" />
                  <Text style={{ fontSize: 19, fontWeight: '900', color: C.text, marginTop: 6 }}>Meet Munimji</Text>
                  <Text style={{ color: C.muted }}>आपकी दुकान का हिसाब, आपकी भाषा में</Text>
                </View>
              </Row>
              <Text style={{ color: C.text, marginTop: 12, lineHeight: 20 }}>
                Munimji warns you <Text style={{ fontWeight: '800' }}>before</Text> money runs short, and fixes it with your permission: collect udhaar, adjust supplier payments, or find the right small loan.
              </Text>
              <Btn title="Activate Munimji" icon="sparkles" onPress={() => router.push('/onboard')} style={{ marginTop: 14 }} />
            </View>
          </Pressable>
        ) : sf ? (
          <Pressable onPress={() => router.push('/munimji')}>
            <Card tone="danger" style={{ borderWidth: 1, borderColor: '#F5B5B7' }}>
              <Row style={{ justifyContent: 'space-between' }}>
                <Pill tone="danger" icon="warning" text={`${Math.round(sf.probability * 100)}% chance · in ${sf.days_away} days`} />
                <Ionicons name="chevron-forward" size={20} color={C.danger} />
              </Row>
              <Text style={{ fontSize: 20, fontWeight: '900', color: C.text, marginTop: 8 }}>
                {HI_DAY[sf.weekday] ?? sf.weekday} ko ~{inr(sf.gap_p50)} kam padenge
              </Text>
              <Sub style={{ marginTop: 4 }}>{shortDate(sf.date)}: money may run short. Munimji has a plan ready, non-loan steps first.</Sub>
              <Btn title="See Munimji's plan" kind="danger" icon="flash" style={{ marginTop: 12 }} onPress={() => router.push('/munimji')} />
            </Card>
          </Pressable>
        ) : (
          <Card tone="success">
            <Row style={{ gap: 8 }}><Ionicons name="shield-checkmark" size={22} color={C.success} /><H>Next 14 days look safe</H></Row>
            <Sub style={{ marginTop: 4 }}>अगले 14 दिन पैसों की कोई कमी नहीं दिख रही। Scan your supplier bills so Munimji knows what's coming.</Sub>
          </Card>
        )}

        {activated && cov ? (
          <Card>
            <Row style={{ justifyContent: 'space-between' }}>
              <View><Sub>Money with you now</Sub><Text style={{ fontSize: 26, fontWeight: '900', color: C.text }}>{inr(forecast!.opening_balance)}</Text></View>
              <View style={{ alignItems: 'flex-end' }}><Sub>Bank {inr(forecast!.bank_balance)}</Sub><Sub>Cash {inr(forecast!.cash_in_hand)}</Sub></View>
            </Row>
            <Row style={{ justifyContent: 'space-between', marginTop: 14, marginBottom: 6 }}>
              <Text style={{ fontWeight: '700', color: C.text }}>Munimji sees {Math.round(cov.score * 100)}% of your money</Text>
            </Row>
            <CoverageMeter value={cov.score} />
            <Row style={{ gap: 6, marginTop: 10, flexWrap: 'wrap' }}>
              <Pill tone="success" icon="checkmark" text="Paytm QR" />
              <Pill tone={cov.sources.aa_bank ? 'success' : 'warn'} icon={cov.sources.aa_bank ? 'checkmark' : 'add'} text="Bank (PhonePe, GPay…)" />
              <Pill tone={cov.sources.cash_voice ? 'success' : 'warn'} icon={cov.sources.cash_voice ? 'checkmark' : 'add'} text="Cash (bolo)" />
            </Row>
          </Card>
        ) : null}

        {activated && prefs ? (
          <Pressable onPress={() => router.push('/privacy')}>
            <Card>
              <Row style={{ gap: 10 }}>
                <Ionicons name={!prefs.soundbox_on ? 'phone-portrait' : prefs.talking_now ? 'volume-high' : 'lock-closed'} size={22} color={C.navy} />
                <View style={{ flex: 1 }}>
                  <Text style={{ fontWeight: '800', color: C.text }}>{!prefs.soundbox_on ? 'Munimji: app only' : prefs.talking_now ? 'Soundbox may speak now' : 'Soundbox is private now'}</Text>
                  <Sub>{prefs.summary}</Sub>
                </View>
                <Ionicons name="chevron-forward" size={20} color={C.muted} />
              </Row>
            </Card>
          </Pressable>
        ) : null}

        {notes.length ? (
          <Card tone="tint">
            <Row style={{ gap: 8, marginBottom: 4 }}><Ionicons name="lock-closed" size={16} color={C.navy} /><Text style={{ fontWeight: '800', color: C.navy }}>Private messages from Munimji</Text></Row>
            {notes.slice(0, 3).map((n, i) => <Sub key={i} style={{ marginTop: 6, color: C.text }}>{n.text}</Sub>)}
          </Card>
        ) : null}

        {y ? (
          <Card>
            <Sub>Yesterday's collection · {y.date}</Sub>
            <Row style={{ justifyContent: 'space-between', marginTop: 8 }}>
              {[['Paytm', y.paytm], ['Other UPI', y.other_upi], ['Card', y.card], ['Cash', y.cash]].map(([l, v]) => (
                <View key={l as string} style={{ alignItems: 'center' }}>
                  <Text style={{ fontWeight: '900', fontSize: 16, color: v === null ? '#B6C2D1' : C.text }}>{v === null ? 'hidden' : inr(v as number)}</Text>
                  <Text style={{ color: C.muted, fontSize: 12 }}>{l}</Text>
                </View>
              ))}
            </Row>
            {!cov?.sources?.aa_bank ? <Sub style={{ marginTop: 8 }}>Paytm sees only its own QR. Link your bank to see PhonePe / GPay payments too.</Sub> : null}
          </Card>
        ) : null}

        <Row style={{ justifyContent: 'space-between', flexWrap: 'wrap', marginTop: 4 }}>
          <Quick icon="document-text" label="Scan khata" sub="Udhaar notebook" onPress={() => router.push({ pathname: '/scan', params: { kind: 'khata' } })} />
          <Quick icon="receipt" label="Scan bill" sub="Supplier invoice" onPress={() => router.push({ pathname: '/scan', params: { kind: 'bill' } })} />
          <Quick icon="mic" label="Bolo Munimji" sub="Hindi · मराठी · English" onPress={() => router.push('/bolo')} />
          <Quick icon={briefLoading ? 'hourglass' : 'sunny'} label="Morning briefing" sub="Soundbox voice" onPress={playBriefing} />
        </Row>

        {udhaar && udhaar.open_count ? (
          <Card tone="tint">
            <Row style={{ justifyContent: 'space-between' }}>
              <View><Sub>Customers owe you (udhaar)</Sub><Text style={{ fontSize: 20, fontWeight: '900', color: C.navy }}>{inr(udhaar.open_total)}</Text></View>
              <Btn title="View" kind="ghost" onPress={() => router.push('/udhaar')} style={{ height: 38 }} />
            </Row>
          </Card>
        ) : null}

        {payments.length ? (
          <Card>
            <H style={{ marginBottom: 6 }}>Just received</H>
            {payments.map((x, i) => (
              <Row key={i} style={{ justifyContent: 'space-between', paddingVertical: 6 }}>
                <Row style={{ gap: 8 }}><Ionicons name="arrow-down-circle" size={20} color={C.success} /><Text style={{ color: C.text }}>{x.customer} · udhaar</Text></Row>
                <Text style={{ fontWeight: '800', color: C.success }}>+{inr(x.amount)}</Text>
              </Row>
            ))}
          </Card>
        ) : null}

        <Pressable onLongPress={async () => { await api.reset(); refresh(); Alert.alert('Demo reset'); }}>
          <Text style={{ textAlign: 'center', color: '#9AA8B8', fontSize: 11, marginVertical: 18 }}>
            Munimji v1.0 · Paytm for Business
          </Text>
        </Pressable>
      </View>
    </ScrollView>
  );
}
