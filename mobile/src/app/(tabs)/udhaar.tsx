import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React from 'react';
import { Alert, Platform, Pressable, RefreshControl, ScrollView, Text, TextInput, View } from 'react-native';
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

export default function LenDen() {
  const insets = useSafeAreaInsets();
  const { udhaar, refresh, loading, forecast, activated, setToast } = useStore();
  const [sending, setSending] = React.useState(false);
  const [seg, setSeg] = React.useState<'lena' | 'dena'>('lena');
  const [bills, setBills] = React.useState<any[]>([]);
  const { t, lang } = useT();
  const loadBills = React.useCallback(() => { api.payables().then((r) => setBills(r.payables)).catch(() => {}); }, []);
  React.useEffect(() => { if (activated) loadBills(); }, [activated, forecast, loadBills]);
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
      <Row style={{ backgroundColor: C.white, borderRadius: 14, padding: 4, marginBottom: 12, borderWidth: 1, borderColor: C.border }}>
        {(['lena', 'dena'] as const).map((k) => {
          const on = seg === k;
          const amt = k === 'lena' ? (udhaar?.open_total ?? 0) : bills.reduce((a, b) => a + b.amount, 0);
          return (
            <Pressable key={k} onPress={() => setSeg(k)} style={{ flex: 1, paddingVertical: 10, borderRadius: 10, alignItems: 'center', backgroundColor: on ? C.navy : 'transparent' }}>
              <Text style={{ fontWeight: '800', color: on ? C.white : C.text }}>{k === 'lena' ? '⬇ ' : '⬆ '}{t(k === 'lena' ? 'seg_lena' : 'seg_dena')}</Text>
              <Text style={{ fontSize: 12, fontWeight: '700', color: on ? '#BFE9FB' : C.muted }}>{inr(amt)}</Text>
            </Pressable>
          );
        })}
      </Row>
      {seg === 'dena' ? <Dena bills={bills} reload={() => { loadBills(); refresh(); }} lang={lang} t={t} setToast={setToast} today={today} /> : <>
      <QuickAdd kind="udhaar" t={t} onSaved={(m) => { setToast({ title: t('added_ok'), body: m, tone: 'success' }); refresh(); }} />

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

function QuickAdd({ kind, t, onSaved }: { kind: 'udhaar' | 'bill'; t: (k: any, v?: any) => string; onSaved: (msg: string) => void }) {
  const [open, setOpen] = React.useState(false);
  const [name, setName] = React.useState('');
  const [amt, setAmt] = React.useState('');
  const [due, setDue] = React.useState(3);
  const [busy, setBusy] = React.useState(false);
  const { forecast } = useStore();
  const base = forecast?.today ?? new Date().toISOString().slice(0, 10);
  const dueIso = (n: number) => { const d = new Date(base + 'T00:00:00'); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  const save = async () => {
    const a = Number(amt.replace(/[^\d.]/g, ''));
    if (!name.trim() || !a) return;
    setBusy(true);
    try {
      if (kind === 'udhaar') await api.addUdhaar(name.trim(), a);
      else await api.addBill(name.trim(), a, dueIso(due));
      onSaved(`${name.trim()} · ${inr(a)}`); setName(''); setAmt(''); setOpen(false);
    } catch (e: any) { onSaved(e.message); } finally { setBusy(false); }
  };
  const input = { borderWidth: 1, borderColor: C.border, borderRadius: 10, paddingHorizontal: 12, height: 44, fontSize: 16, color: C.text, backgroundColor: C.white } as const;
  if (!open) return (
    <Row style={{ gap: 8, marginBottom: 12 }}>
      <Btn title={t(kind === 'udhaar' ? 'add_udhaar' : 'add_bill')} icon="create" kind="secondary" style={{ flex: 1 }} onPress={() => setOpen(true)} />
      <Btn title={t(kind === 'udhaar' ? 'a_khata' : 'a_bill')} icon="camera" kind="ghost" style={{ flex: 1 }}
        onPress={() => router.push({ pathname: '/scan', params: { kind: kind === 'udhaar' ? 'khata' : 'bill' } })} />
    </Row>
  );
  return (
    <Card>
      <HeadL k={kind === 'udhaar' ? 'add_udhaar' : 'add_bill'} />
      <TextInput value={name} onChangeText={setName} placeholder={t(kind === 'udhaar' ? 'f_name' : 'f_payee')} placeholderTextColor="#9AA8B8" style={[input, { marginTop: 10 }]} />
      <TextInput value={amt} onChangeText={setAmt} placeholder={t('f_amount')} keyboardType="numeric" placeholderTextColor="#9AA8B8" style={[input, { marginTop: 8 }]} />
      {kind === 'bill' ? (
        <Row style={{ gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
          <Sub>{t('f_due')}:</Sub>
          {([[0, 'due_today'], [1, 'due_tmr'], [3, 'due_3'], [7, 'due_7']] as const).map(([n, k]) => (
            <Pressable key={k} onPress={() => setDue(n)} style={{ paddingHorizontal: 12, height: 32, borderRadius: 16, justifyContent: 'center', backgroundColor: due === n ? C.navy : C.tint }}>
              <Text style={{ color: due === n ? C.white : C.navy, fontWeight: '700', fontSize: 13 }}>{t(k)}</Text>
            </Pressable>
          ))}
        </Row>
      ) : null}
      <Row style={{ gap: 8, marginTop: 12 }}>
        <Btn title={t('save')} icon="checkmark" loading={busy} style={{ flex: 1 }} onPress={save} />
        <Btn title={t('cancel')} kind="ghost" style={{ flex: 1 }} onPress={() => setOpen(false)} />
      </Row>
    </Card>
  );
}

function Dena({ bills, reload, lang, t, setToast, today }: { bills: any[]; reload: () => void; lang: Lang; t: (k: any, v?: any) => string; setToast: any; today: string }) {
  const sorted = [...bills].sort((a, b) => a.due_date.localeCompare(b.due_date));
  const in7 = sorted.filter((b) => daysBetween(today, b.due_date) <= 7).reduce((a, b) => a + b.amount, 0);
  return (
    <>
      <QuickAdd kind="bill" t={t} onSaved={(m) => { setToast({ title: t('added_ok'), body: m, tone: 'success' }); reload(); }} />
      <Card>
        <Row style={{ justifyContent: 'space-between' }}>
          <View><Sub>{t('bills_due', { n: sorted.length })}</Sub><Text style={{ fontSize: 28, fontWeight: '900', color: C.navy }}>{inr(sorted.reduce((a, b) => a + b.amount, 0))}</Text></View>
          <View style={{ alignItems: 'flex-end' }}><Sub>{t('next7')}</Sub><Text style={{ fontSize: 18, fontWeight: '900', color: C.danger }}>{inr(in7)}</Text></View>
        </Row>
      </Card>
      {!sorted.length ? <Card><Sub>{t('no_bills')}</Sub></Card> : (
        <Card style={{ paddingVertical: 4 }}>
          {sorted.map((b, i) => {
            const d = daysBetween(today, b.due_date);
            return (
              <Row key={b.id} style={{ gap: 12, paddingVertical: 12, borderBottomWidth: i === sorted.length - 1 ? 0 : 1, borderColor: C.border }}>
                <View style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center' }}>
                  <Ionicons name={b.kind === 'rent' ? 'home' : b.kind === 'salary' ? 'person' : b.kind === 'utility' ? 'flash' : 'cube'} size={20} color={C.navy} />
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={{ fontWeight: '800', color: C.text, fontSize: 15 }} numberOfLines={1}>{b.payee}</Text>
                  <Text style={{ fontSize: 12, color: d <= 2 ? C.danger : C.muted, fontWeight: d <= 2 ? '700' : '400' }}>{dayL(b.due_date, lang)} · {t(b.flexible ? 'flexible' : 'fixed')}</Text>
                </View>
                <Text style={{ fontWeight: '900', color: C.text, fontSize: 15 }}>{inr(b.amount)}</Text>
              </Row>
            );
          })}
        </Card>
      )}
      <Btn title={t('full_plan')} kind="ghost" style={{ marginTop: 8 }} onPress={() => router.navigate('/munimji')} />
    </>
  );
}
