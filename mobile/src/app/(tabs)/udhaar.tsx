import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React from 'react';
import { RefreshControl, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useStore } from '../../lib/store';
import { C, inr } from '../../lib/theme';
import { Btn, Card, H, Pill, Row, Sub } from '../../ui/kit';

const STATUS: Record<string, { t: string; tone: any }> = {
  open: { t: 'Open', tone: 'warn' }, link_sent: { t: 'Link sent', tone: 'info' }, paid: { t: 'Paid ✓', tone: 'success' },
};

export default function Udhaar() {
  const insets = useSafeAreaInsets();
  const { udhaar, refresh, loading } = useStore();
  const entries = udhaar?.entries ?? [];
  const paid = entries.filter((e) => e.status === 'paid').reduce((a, b) => a + b.amount, 0);
  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12, paddingBottom: 40 }}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={refresh} />}>
      <Text style={{ fontSize: 24, fontWeight: '900', color: C.navy }}>Udhaar khata</Text>
      <Sub style={{ marginBottom: 12 }}>उधार · money your customers owe you</Sub>
      <Card tone="tint">
        <Row style={{ justifyContent: 'space-between' }}>
          <View><Sub>Still to collect</Sub><Text style={{ fontSize: 26, fontWeight: '900', color: C.navy }}>{inr(udhaar?.open_total ?? 0)}</Text></View>
          <View style={{ alignItems: 'flex-end' }}><Sub>Collected via Paytm</Sub><Text style={{ fontSize: 18, fontWeight: '900', color: C.success }}>{inr(paid)}</Text></View>
        </Row>
      </Card>
      {!entries.length ? (
        <Card>
          <Row style={{ gap: 8 }}><Ionicons name="camera" size={22} color={C.navy} /><H>No khata yet</H></Row>
          <Sub style={{ marginTop: 4 }}>Take a photo of your udhaar notebook. Munimji reads Hindi handwriting.</Sub>
          <Btn title="Scan khata" icon="document-text" style={{ marginTop: 12 }} onPress={() => router.push({ pathname: '/scan', params: { kind: 'khata' } })} />
        </Card>
      ) : (
        <Card>
          {entries.map((e, i) => (
            <Row key={e.id} style={{ justifyContent: 'space-between', paddingVertical: 10, borderBottomWidth: i < entries.length - 1 ? 1 : 0, borderColor: C.border }}>
              <View style={{ flex: 1 }}>
                <Text style={{ fontWeight: '800', color: C.text }}>{e.customer}</Text>
                <Sub>{e.customer_local ? `${e.customer_local} · ` : ''}since {e.given_date.slice(8)}/{e.given_date.slice(5, 7)}</Sub>
              </View>
              <View style={{ alignItems: 'flex-end', gap: 4 }}>
                <Text style={{ fontWeight: '900', color: e.status === 'paid' ? C.success : C.text }}>{inr(e.amount)}</Text>
                <Pill text={STATUS[e.status]?.t ?? e.status} tone={STATUS[e.status]?.tone ?? 'info'} />
              </View>
            </Row>
          ))}
        </Card>
      )}
      {entries.length ? <Btn title="Scan another page" kind="ghost" icon="add" onPress={() => router.push({ pathname: '/scan', params: { kind: 'khata' } })} /> : null}
    </ScrollView>
  );
}
