import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React from 'react';
import { Alert, Platform, RefreshControl, ScrollView, Text, View } from 'react-native';
import { api } from '../../lib/api';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { dayL, Key, Lang, tr } from '../../lib/i18n';
import { useStore } from '../../lib/store';
import { C, daysBetween, inr } from '../../lib/theme';
import { Btn, Card, Pill, Row, Sub } from '../../ui/kit';
import { Locked } from '../../ui/Locked';
import { HeadL, SuniyeButton, Title, useT } from '../../ui/Suniye';

const STATUS: Record<string, { k: Key; tone: any }> = {
  open: { k: 'st_open', tone: 'warn' }, link_sent: { k: 'st_link', tone: 'info' }, paid: { k: 'st_paid', tone: 'success' },
};
const AGE: { k: Key; max: number; color: string }[] = [
  { k: 'b_0_7', max: 7, color: '#9CC7F0' },
  { k: 'b_8_14', max: 14, color: C.warn },
  { k: 'b_15', max: 1e9, color: C.danger },
];
const AVATAR = ['#2A78D6', '#EB6834', '#1BAF7A', '#7C5CD6', '#C2417A', '#0E8C9A'];

export default function Udhaar() {
  const insets = useSafeAreaInsets();
  const { udhaar, refresh, loading, forecast, activated, setToast } = useStore();
  const [sending, setSending] = React.useState(false);
  const { t, lang } = useT();
  const today = forecast?.today ?? new Date().toISOString().slice(0, 10);
  const entries = (udhaar?.entries ?? []).map((e) => ({ ...e, age: daysBetween(e.given_date, today) }));
  const open = entries.filter((e) => e.status !== 'paid').sort((a, b) => b.amount - a.amount);
  const paidList = entries.filter((e) => e.status === 'paid');
  const paid = paidList.reduce((a, b) => a + b.amount, 0);
  const openTotal = udhaar?.open_total ?? 0;
  const buckets = AGE.map((b, i) => ({ ...b, sum: open.filter((e) => e.age <= b.max && (i === 0 || e.age > AGE[i - 1].max)).reduce((a, e) => a + e.amount, 0) }));
  const oldest = open.reduce((m: any, e) => (e.age > (m?.age ?? -1) ? e : m), null);
  const nameOf = (e: any) => (lang !== 'en' && e.customer_local ? e.customer_local : e.customer);

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12, paddingBottom: 160 }}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={refresh} />}>
      <Title k="u_title" sub={t('u_sub')} right={activated ? <SuniyeButton screen="udhaar" /> : undefined} />
      <View style={{ height: 12 }} />
      {!activated ? <Locked k="lock_udhaar" icon="book" /> : <>

      <Card>
        <Row style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <View>
            <Sub>{t('to_collect_n', { n: open.length })}</Sub>
            <Text style={{ fontSize: 28, fontWeight: '900', color: C.navy }}>{inr(openTotal)}</Text>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Sub>{t('via_paytm')}</Sub>
            <Text style={{ fontSize: 18, fontWeight: '900', color: C.success }}>{inr(paid)}</Text>
          </View>
        </Row>
        {openTotal ? (
          <>
            <View style={{ flexDirection: 'row', height: 10, borderRadius: 5, overflow: 'hidden', gap: 2, marginTop: 14 }}>
              {buckets.filter((b) => b.sum > 0).map((b) => <View key={b.k} style={{ flex: b.sum, backgroundColor: b.color }} />)}
            </View>
            <Row style={{ gap: 12, marginTop: 8, flexWrap: 'wrap' }}>
              {buckets.map((b) => (
                <Row key={b.k} style={{ gap: 5 }}>
                  <View style={{ width: 8, height: 8, borderRadius: 2, backgroundColor: b.color }} />
                  <Text style={{ fontSize: 11, color: C.muted }}>{t(b.k)} <Text style={{ color: C.text, fontWeight: '700' }}>{inr(b.sum)}</Text></Text>
                </Row>
              ))}
            </Row>
            {oldest ? <Sub style={{ marginTop: 10 }}>{t('oldest', { n: nameOf(oldest), a: inr(oldest.amount), d: oldest.age })}</Sub> : null}
            <Btn title={t('send_links')} icon="paper-plane" loading={sending} style={{ marginTop: 12 }} onPress={() => {
              const msg = t('send_confirm', { n: open.filter((e) => e.status === 'open').length, x: inr(open.filter((e) => e.status === 'open').reduce((a, e) => a + e.amount, 0)) });
              const go = async () => {
                setSending(true);
                try { const r = await api.remind(); setToast({ title: t('links_sent_toast', { n: r.sent.length }), body: r.sent.map((s) => s.customer).join(', '), tone: 'success' }); refresh(); }
                catch (e: any) { setToast({ title: 'Munimji', body: e.message, tone: 'warn' }); }
                finally { setSending(false); }
              };
              if (Platform.OS === 'web') { if (window.confirm(msg)) go(); }
              else Alert.alert(t('send_links'), msg, [{ text: t('cancel'), style: 'cancel' }, { text: 'Haan, karo', onPress: go }]);
            }} disabled={!open.some((e) => e.status === 'open')} />
            <Btn title={t('full_plan')} kind="ghost" style={{ marginTop: 8 }} onPress={() => router.navigate('/munimji')} />
            <Sub style={{ textAlign: 'center', marginTop: 6, fontSize: 11 }}>{t('collect_note')}</Sub>
          </>
        ) : null}
      </Card>

      {!entries.length ? (
        <Card>
          <Row style={{ gap: 8 }}><Ionicons name="camera" size={22} color={C.navy} /><HeadL k="no_khata" /></Row>
          <Sub style={{ marginTop: 4 }}>{t('no_khata_sub')}</Sub>
          <Btn title={t('a_khata')} icon="document-text" style={{ marginTop: 12 }} onPress={() => router.push({ pathname: '/scan', params: { kind: 'khata' } })} />
        </Card>
      ) : (
        <>
          {open.length ? <HeadL k="to_collect" style={{ marginBottom: 8, marginTop: 4 }} /> : null}
          {open.length ? <Card style={{ paddingVertical: 4 }}>{open.map((e, i) => <EntryRow key={e.id} e={e} last={i === open.length - 1} lang={lang} />)}</Card> : null}
          {paidList.length ? <HeadL k="paid_back" style={{ marginBottom: 8, marginTop: 4 }} /> : null}
          {paidList.length ? <Card style={{ paddingVertical: 4 }}>{paidList.map((e, i) => <EntryRow key={e.id} e={e} last={i === paidList.length - 1} lang={lang} />)}</Card> : null}
          <Btn title={t('scan_more')} kind="ghost" icon="add" onPress={() => router.push({ pathname: '/scan', params: { kind: 'khata' } })} />
        </>
      )}
      </>}
    </ScrollView>
  );
}

function EntryRow({ e, last, lang }: { e: any; last: boolean; lang: Lang }) {
  const initials = e.customer.split(' ').map((w: string) => w[0]).slice(0, 2).join('').toUpperCase();
  const color = AVATAR[[...e.customer].reduce((a: number, ch: string) => a + ch.charCodeAt(0), 0) % AVATAR.length];
  const paid = e.status === 'paid';
  const ageColor = e.age > 14 ? C.danger : e.age > 7 ? '#9A6200' : C.muted;
  const local = lang !== 'en' && e.customer_local;
  return (
    <Row style={{ gap: 12, paddingVertical: 12, borderBottomWidth: last ? 0 : 1, borderColor: C.border }}>
      <View style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: color + '22', alignItems: 'center', justifyContent: 'center' }}>
        <Text style={{ color, fontWeight: '900' }}>{initials}</Text>
      </View>
      <View style={{ flex: 1 }}>
        <Text style={{ fontWeight: '800', color: C.text, fontSize: 15 }}>{local ? e.customer_local : e.customer}</Text>
        <Text style={{ fontSize: 12, color: C.muted, marginTop: 1 }}>
          {local ? `${e.customer} · ` : e.customer_local ? `${e.customer_local} · ` : ''}
          {paid ? tr(lang, 'paid_on', { d: e.paid_at ? dayL(e.paid_at, lang, false) : '' })
            : <Text style={{ color: ageColor, fontWeight: e.age > 7 ? '700' : '400' }}>{tr(lang, 'age_since', { n: e.age, d: dayL(e.given_date, lang, false) })}</Text>}
        </Text>
      </View>
      <View style={{ alignItems: 'flex-end', gap: 4 }}>
        <Text style={{ fontWeight: '900', color: paid ? C.success : C.text, fontSize: 15 }}>{inr(e.amount)}</Text>
        <Pill text={STATUS[e.status] ? tr(lang, STATUS[e.status].k) : e.status} tone={STATUS[e.status]?.tone ?? 'info'} />
      </View>
    </Row>
  );
}
