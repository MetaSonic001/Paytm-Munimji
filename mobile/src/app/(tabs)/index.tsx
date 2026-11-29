import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React, { useState } from 'react';
import { Alert, Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../lib/api';
import { chanceWords, dayL, en, weekdayFull } from '../../lib/i18n';
import { playUrl } from '../../lib/speaker';
import { useStore } from '../../lib/store';
import { C, daysBetween, inr, R, shadow } from '../../lib/theme';
import { Delta, Sparkline } from '../../ui/charts';
import { Btn, Card, CoverageMeter, H, PaytmWordmark, Pill, Row, Sub } from '../../ui/kit';
import { HeadL, LangSwitch, SuniyeButton, useT } from '../../ui/Suniye';
import { SuggestionCard } from '../../ui/Suggestion';
import { LiveTodayCard } from '../../ui/LiveToday';

function Action({ icon, label, sub, onPress, busy, locked }: { icon: any; label: string; sub?: string; onPress: () => void; busy?: boolean; locked?: boolean }) {
  return (
    <Pressable onPress={onPress} accessibilityLabel={label} style={({ pressed }) => ({ flex: 1, alignItems: 'center', opacity: pressed ? 0.7 : 1 })}>
      <View style={{ width: 54, height: 54, borderRadius: 27, backgroundColor: C.tint, alignItems: 'center', justifyContent: 'center' }}>
        <Ionicons name={busy ? 'hourglass' : icon} size={26} color={locked ? '#8A99AD' : C.navy} />
        {locked ? <View style={{ position: 'absolute', right: -2, bottom: -2, width: 20, height: 20, borderRadius: 10, backgroundColor: C.white, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="lock-closed" size={12} color={C.muted} /></View> : null}
      </View>
      <Text style={{ fontWeight: '800', color: C.text, fontSize: 13, marginTop: 6, textAlign: 'center' }}>{label}</Text>
      {sub ? <Text style={{ color: C.muted, fontSize: 10, textAlign: 'center' }}>{sub}</Text> : null}
    </Pressable>
  );
}

function SectionHead({ title, sub, action, onPress }: { title: string; sub?: string; action?: string; onPress?: () => void }) {
  return (
    <Row style={{ justifyContent: 'space-between', marginTop: 6, marginBottom: 8 }}>
      <View>
        <Text style={{ fontWeight: '900', color: C.text, fontSize: 17 }}>{title}</Text>
        {sub ? <Text style={{ fontSize: 11, color: C.muted }}>{sub}</Text> : null}
      </View>
      {action ? <Pressable onPress={onPress} hitSlop={8}><Text style={{ color: C.blue, fontWeight: '800' }}>{action}</Text></Pressable> : null}
    </Row>
  );
}

export default function Home() {
  const insets = useSafeAreaInsets();
  const { forecast, merchant, udhaar, activated, loading, error, refresh, payments, prefs, notes, insights, setToast } = useStore();
  const { t, lang } = useT();
  const [briefLoading, setBriefLoading] = useState(false);
  const p = merchant?.profile;
  const y = merchant?.money_map?.yesterday;
  const sf = forecast?.shortfall;
  const cov = forecast?.coverage;
  const ser = insights?.series ?? [];
  const yTotal = y ? [y.paytm, y.other_upi, y.card, y.cash].reduce((a: number, v: any) => a + (v || 0), 0) : null;
  const sameDayLastWeek = ser.length >= 8 ? ser[ser.length - 8].total : null;
  const yChg = ser.length >= 8 && sameDayLastWeek ? ((ser[ser.length - 1].total - sameDayLastWeek) / sameDayLastWeek) * 100 : null;
  const tips = (insights?.suggestions ?? []).filter((x) => x.id !== 'gap');
  const due = (insights?.upcoming ?? []).slice(0, 3);
  const two = lang !== 'en';   // show small English under Hindi/Marathi labels

  const playBriefing = async () => {
    setBriefLoading(true);
    try { const b = await api.briefing(lang); await playUrl(b.audio_url); Alert.alert('Munimji', b.text); }
    catch (e: any) { Alert.alert('Briefing', e.message); }
    finally { setBriefLoading(false); }
  };
  const sbText = !prefs ? '' : !prefs.soundbox_on ? t('sb_off')
    : prefs.soundbox?.preset === 'anytime' ? t('sb_anytime') : prefs.soundbox?.preset === 'never' ? t('sb_never') : t('sb_shop_closed');

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} refreshControl={<RefreshControl refreshing={loading} onRefresh={refresh} />}>
      {/* Paytm-style header */}
      <View style={{ backgroundColor: C.navy, paddingTop: insets.top + 10, paddingHorizontal: 16, paddingBottom: 56 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <Row style={{ gap: 6 }}><PaytmWordmark light size={24} /><Text style={{ color: '#BFE9FB', fontWeight: '700', marginTop: 4 }}>for Business</Text></Row>
          <LangSwitch light />
        </Row>
        <Row style={{ justifyContent: 'space-between', alignItems: 'flex-end', marginTop: 16 }}>
          <View style={{ flex: 1 }}>
            <Text style={{ color: C.white, fontSize: 22, fontWeight: '800' }}>{p?.shop_name ?? 'Rahul General Stores'}</Text>
            <Text style={{ color: '#BFE9FB', marginTop: 2 }}>{p?.owner ?? 'Rahul Sharma'} · {p?.area ?? 'Borivali West'}, Mumbai</Text>
          </View>
          <SuniyeButton screen="home" light />
        </Row>

        {y ? (
          <View style={{ marginTop: 18, flexDirection: 'row', alignItems: 'flex-end', gap: 12 }}>
            <View style={{ flex: 1 }}>
              <Text style={{ color: '#BFE9FB', fontSize: 12, fontWeight: '700' }}>
                {t('yday_sales')} · {dayL(y.date, lang).toUpperCase()}{!cov?.sources?.aa_bank ? ` · ${t('qr_only')}` : ''}
              </Text>
              <Text style={{ color: C.white, fontSize: 30, fontWeight: '900', marginTop: 2 }}>{inr(yTotal)}</Text>
              <Delta pct={yChg} light suffix={t('vs_last', { d: weekdayFull(y.date, lang) })} />
            </View>
            {ser.length ? <View style={{ width: 104 }}><Sparkline values={ser.slice(-14).map((d) => d.total)} width={104} height={40} /></View> : null}
          </View>
        ) : null}
        {y ? (
          <Row style={{ gap: 6, marginTop: 10, flexWrap: 'wrap' }}>
            {([[t('paytm'), y.paytm], [t('other_upi'), y.other_upi], [t('card'), y.card], [t('cash'), y.cash]] as [string, number | null][]).map(([l, v]) => (
              <View key={l} style={{ flexDirection: 'row', alignItems: 'center', gap: 4, backgroundColor: 'rgba(255,255,255,0.1)', borderRadius: 999, paddingHorizontal: 9, paddingVertical: 3 }}>
                {v === null ? <Ionicons name="lock-closed" size={10} color="#8FB4D9" /> : null}
                <Text style={{ color: v === null ? '#8FB4D9' : '#E6F4FF', fontSize: 12 }}>{l} {v === null ? '' : inr(v)}</Text>
              </View>
            ))}
          </Row>
        ) : null}
      </View>

      <View style={{ paddingHorizontal: 16, marginTop: -40 }}>
        {error ? (
          <Card tone="danger"><H>Server not reachable</H><Sub>{error}</Sub><Sub style={{ marginTop: 6 }}>Check that phone and laptop are on the same Wi-Fi.</Sub></Card>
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
                  <Pill text={t('meet_pill')} />
                  <Text style={{ fontSize: 19, fontWeight: '900', color: C.text, marginTop: 6 }}>{t('meet_title')}</Text>
                  {two ? <Text style={{ color: C.muted, fontSize: 12 }}>{en('meet_title')} · AI cash-flow manager</Text> : null}
                </View>
              </Row>
              <Text style={{ color: C.text, marginTop: 12, lineHeight: 22, fontSize: 15 }}>{t('meet_body')}</Text>
              <Btn title={t('activate')} icon="sparkles" onPress={() => router.push('/onboard')} style={{ marginTop: 14 }} />
            </View>
          </Pressable>
        ) : sf ? (
          <Pressable onPress={() => router.navigate('/munimji')}>
            <Card tone="danger" style={{ borderWidth: 1, borderColor: '#F5B5B7' }}>
              <Row style={{ justifyContent: 'space-between' }}>
                <Pill tone="danger" icon="warning" text={`${chanceWords(sf.probability, lang)} · ${t('in_n_days', { n: sf.days_away })}`} />
                <Ionicons name="chevron-forward" size={20} color={C.danger} />
              </Row>
              <Text style={{ fontSize: 21, fontWeight: '900', color: C.text, marginTop: 8 }}>
                {t('gap_title', { day: weekdayFull(sf.date, lang), g: inr(sf.gap_p50) })}
              </Text>
              {two ? <Text style={{ fontSize: 12, color: C.muted }}>{en('gap_title', { day: weekdayFull(sf.date, 'en'), g: inr(sf.gap_p50) })} · {Math.round(sf.probability * 100)}% chance</Text> : null}
              <Sub style={{ marginTop: 4 }}>{t('gap_sub', { date: dayL(sf.date, lang) })}</Sub>
              <Btn title={t('see_plan')} kind="danger" icon="flash" style={{ marginTop: 12 }} onPress={() => router.navigate('/munimji')} />
            </Card>
          </Pressable>
        ) : (
          <Card tone="success">
            <Row style={{ gap: 8 }}><Ionicons name="shield-checkmark" size={22} color={C.success} /><HeadL k="safe_title" /></Row>
            <Sub style={{ marginTop: 4 }}>{t('safe_sub')}</Sub>
          </Card>
        )}

        {insights?.today ? <LiveTodayCard d={insights.today} active={activated} /> : null}

        <Card style={{ paddingVertical: 14 }}>
          <Row>
            <Action locked={!activated} icon="document-text" label={t('a_khata')} sub={two ? en('a_khata') : undefined} onPress={() => (activated ? router.push({ pathname: '/scan', params: { kind: 'khata' } }) : router.push('/onboard'))} />
            <Action locked={!activated} icon="receipt" label={t('a_bill')} sub={two ? en('a_bill') : undefined} onPress={() => (activated ? router.push({ pathname: '/scan', params: { kind: 'bill' } }) : router.push('/onboard'))} />
            <Action locked={!activated} icon="mic" label={t('a_bolo')} sub={two ? 'Speak' : undefined} onPress={() => (activated ? router.navigate('/bolo') : router.push('/onboard'))} />
            <Action locked={!activated} icon="sunny" label={t('a_brief')} sub={two ? en('a_brief') : undefined} busy={briefLoading} onPress={() => (activated ? playBriefing() : router.push('/onboard'))} />
          </Row>
        </Card>

        {activated ? (
          <Card style={{ paddingVertical: 12 }}>
            <Row style={{ gap: 8 }}>
              <Btn title="Munimji ko call karein" icon="call" kind="secondary" style={{ flex: 1, height: 44 }} onPress={async () => {
                try { const c = await api.callRahul('merchant_inbound'); router.push({ pathname: '/call', params: { id: String(c.id), inbound: '1' } }); }
                catch (e: any) { setToast({ title: 'Munimji', body: e.message, tone: 'warn' }); }
              }} />
              <Btn title="Mujhe call karo" icon="call-outline" kind="ghost" style={{ flex: 1, height: 44 }} onPress={async () => {
                try { const c = await api.callRahul('merchant_checkin'); if (c.status === 'blocked') setToast({ title: 'Munimji', body: (c.policy?.checks || []).filter((x: any) => !x.ok).map((x: any) => x.detail).join('; '), tone: 'warn' }); }
                catch (e: any) { setToast({ title: 'Munimji', body: e.message, tone: 'warn' }); }
              }} />
            </Row>
            <Sub style={{ marginTop: 6, fontSize: 11, textAlign: 'center' }}>Helpline works from any phone · Munimji also calls you for the weekly hisaab</Sub>
          </Card>
        ) : null}

        {activated && cov ? (
          <Card>
            <Row style={{ justifyContent: 'space-between' }}>
              <View><Sub>{t('money_now')}</Sub><Text style={{ fontSize: 26, fontWeight: '900', color: C.text }}>{inr(forecast!.opening_balance)}</Text></View>
              <View style={{ alignItems: 'flex-end' }}><Sub>{t('bank')} {inr(forecast!.bank_balance)}</Sub><Sub>{t('cash')} {inr(forecast!.cash_in_hand)}</Sub></View>
            </Row>
            <Text style={{ fontWeight: '700', color: C.text, marginTop: 14, marginBottom: 6 }}>{t('sees_pct', { p: Math.round(cov.score * 100) })}</Text>
            <CoverageMeter value={cov.score} />
            <Row style={{ gap: 6, marginTop: 10, flexWrap: 'wrap' }}>
              <Pill tone="success" icon="checkmark" text={t('s_paytm')} />
              <Pill tone={cov.sources.aa_bank ? 'success' : 'warn'} icon={cov.sources.aa_bank ? 'checkmark' : 'add'} text={t('bank_apps')} />
              <Pill tone={cov.sources.cash_voice ? 'success' : 'warn'} icon={cov.sources.cash_voice ? 'checkmark' : 'add'} text={t('cash_bolo')} />
            </Row>
          </Card>
        ) : null}

        {notes.length ? (
          <Card tone="tint">
            <Row style={{ gap: 8, marginBottom: 4 }}><Ionicons name="lock-closed" size={16} color={C.navy} /><Text style={{ fontWeight: '800', color: C.navy }}>{t('private_msgs')}</Text></Row>
            {notes.slice(0, 3).map((n, i) => <Sub key={i} style={{ marginTop: 6, color: C.text }}>{n.text}</Sub>)}
          </Card>
        ) : null}

        {activated && tips.length ? (
          <View>
            <SectionHead title={t('salah_title')} sub={two ? en('salah_title') : undefined} action={t('see_all', { n: insights!.suggestions.length })} onPress={() => router.push('/salah')} />
            {tips.slice(0, 2).map((x) => <SuggestionCard key={x.id} s={x} compact onAction={(r) => router.navigate(r as any)} />)}
          </View>
        ) : null}

        {activated && due.length ? (
          <Card>
            <Row style={{ justifyContent: 'space-between', marginBottom: 4 }}>
              <HeadL k="coming_up" />
              <Pressable onPress={() => router.navigate('/hisaab')} hitSlop={8}><Text style={{ color: C.blue, fontWeight: '800' }}>{t('all_payments')}</Text></Pressable>
            </Row>
            {due.map((d, i) => {
              const dd = forecast ? daysBetween(forecast.today, d.due_date) : null;
              return (
                <Row key={d.id} style={{ justifyContent: 'space-between', paddingVertical: 8, borderBottomWidth: i < due.length - 1 ? 1 : 0, borderColor: C.border }}>
                  <View style={{ flex: 1 }}>
                    <Text style={{ color: C.text, fontWeight: '700' }} numberOfLines={1}>{d.payee}</Text>
                    <Sub>{dayL(d.due_date, lang)}{dd !== null ? ` · ${t('in_days', { n: dd })}` : ''}</Sub>
                  </View>
                  <Text style={{ fontWeight: '800', color: C.text }}>{inr(d.amount)}</Text>
                </Row>
              );
            })}
          </Card>
        ) : null}

        {udhaar && udhaar.open_count ? (
          <Card tone="tint">
            <Row style={{ justifyContent: 'space-between' }}>
              <View><Sub>{t('owe_you')}</Sub><Text style={{ fontSize: 20, fontWeight: '900', color: C.navy }}>{inr(udhaar.open_total)}</Text></View>
              <Btn title={t('view')} kind="ghost" onPress={() => router.navigate('/udhaar')} style={{ height: 38 }} />
            </Row>
          </Card>
        ) : null}

        {activated && prefs ? (
          <Pressable onPress={() => router.push('/privacy')}>
            <Card>
              <Row style={{ gap: 10 }}>
                <Ionicons name={!prefs.soundbox_on ? 'phone-portrait' : prefs.talking_now ? 'volume-high' : 'lock-closed'} size={22} color={C.navy} />
                <View style={{ flex: 1 }}>
                  <Text style={{ fontWeight: '800', color: C.text }}>{!prefs.soundbox_on ? t('sb_app_only') : prefs.talking_now ? t('sb_speaking') : t('sb_private')}</Text>
                  <Sub>{sbText}</Sub>
                </View>
                <Ionicons name="chevron-forward" size={20} color={C.muted} />
              </Row>
            </Card>
          </Pressable>
        ) : null}

        {payments.length ? (
          <Card>
            <H style={{ marginBottom: 6 }}>{t('just_received')}</H>
            {payments.map((x, i) => (
              <Row key={i} style={{ justifyContent: 'space-between', paddingVertical: 6 }}>
                <Row style={{ gap: 8 }}><Ionicons name="arrow-down-circle" size={20} color={C.success} /><Text style={{ color: C.text }}>{x.customer} · {t('tab_udhaar')}</Text></Row>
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
      <View style={{ height: 120 }} />
    </ScrollView>
  );
}
