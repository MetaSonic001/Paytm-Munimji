import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import React, { useState } from 'react';
import { Pressable, ScrollView, Share, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, Plan } from '../../lib/api';
import { chanceWords, dayL, en, labelL, weekdayFull } from '../../lib/i18n';
import { playUrl } from '../../lib/speaker';
import { useStore } from '../../lib/store';
import { C, inr } from '../../lib/theme';
import { ForecastChart } from '../../ui/ForecastChart';
import { Btn, Card, H, Pill, Row, Sub } from '../../ui/kit';
import { Locked } from '../../ui/Locked';
import { HeadL, SuniyeButton, Title, useT } from '../../ui/Suniye';

const ICON: Record<string, any> = { collect_udhaar: 'people', split_supplier: 'swap-horizontal', credit: 'card' };

export default function Munimji() {
  const insets = useSafeAreaInsets();
  const { forecast, refresh, setToast, resetKey, activated } = useStore();
  const { t, lang } = useT();
  const two = lang !== 'en';
  const [why, setWhy] = useState(true);
  const [plan, setPlan] = useState<{ thread_id: string; plan: Plan } | null>(null);
  const [sel, setSel] = useState<number[]>([]);
  const [busy, setBusy] = useState<'plan' | 'approve' | null>(null);
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const sf = forecast?.shortfall;
  React.useEffect(() => { setPlan(null); setResult(null); setSel([]); setErr(null); }, [resetKey]);

  const getPlan = async () => {
    setBusy('plan'); setErr(null); setResult(null);
    try {
      const p = await api.plan();
      setPlan(p);
      setSel(p.plan.options.filter((o) => o.kind === 'collect_udhaar').map((o) => o.action_id));
    } catch (e: any) { setErr(e.message); } finally { setBusy(null); }
  };
  const approve = async () => {
    if (!plan) return;
    setBusy('approve');
    try {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      const r = await api.approve(plan.thread_id, sel);
      setResult(r); setPlan(null);
      setToast({ title: 'Plan approved', body: 'Munimji is on it. Links sent, supplier informed.', tone: 'success' });
      refresh();
    } catch (e: any) { setErr(e.message); } finally { setBusy(null); }
  };
  const narrative = plan?.plan.narrative;

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12, paddingBottom: 160 }}>
      <Title k="tab_munimji" sub={t('m_sub')} right={activated ? <SuniyeButton screen="munimji" /> : undefined} />
      <View style={{ height: 12 }} />
      {!activated ? <Locked k="lock_munimji" icon="pulse" /> : null}

      {activated && sf ? (
        <Card tone="danger">
          <Pill tone="danger" icon="warning" text={`${chanceWords(sf.probability, lang)} · ${Math.round(sf.probability * 100)}%`} />
          <Text style={{ fontSize: 22, fontWeight: '900', color: C.text, marginTop: 8 }}>{t('gap_title', { day: weekdayFull(sf.date, lang), g: inr(sf.gap_p50) })}</Text>
          {two ? <Text style={{ fontSize: 12, color: C.muted }}>{en('gap_title', { day: weekdayFull(sf.date, 'en'), g: inr(sf.gap_p50) })}</Text> : null}
          <Sub style={{ marginTop: 2 }}>{dayL(sf.date, lang)} · {t('bad_case', { x: inr(sf.gap_p80) })} · {t('in_n_days', { n: sf.days_away })}</Sub>
        </Card>
      ) : activated && forecast ? (
        <Card tone="success">
          <Row style={{ gap: 8 }}><Ionicons name="shield-checkmark" size={22} color={C.success} /><HeadL k="no_short" /></Row>
          <Sub style={{ marginTop: 4 }}>{t('lowest', { x: inr(Math.min(...forecast.days.map((d) => d.balance_p50))) })}</Sub>
        </Card>
      ) : null}

      {activated && forecast?.days.length ? (
        <Card>
          <Row style={{ justifyContent: 'space-between', marginBottom: 8, alignItems: 'flex-start' }}>
            <HeadL k="next14" />
            <Sub>{t('tap_day')}</Sub>
          </Row>
          <ForecastChart days={forecast.days} shortDate={sf?.date} />
          <Sub style={{ marginTop: 8, fontSize: 11 }}>{t('includes')}</Sub>
        </Card>
      ) : null}

      {sf ? (
        <Card>
          <Pressable onPress={() => setWhy(!why)}>
            <Row style={{ justifyContent: 'space-between' }}>
              <HeadL k="why" />
              <Ionicons name={why ? 'chevron-up' : 'chevron-down'} size={20} color={C.muted} />
            </Row>
          </Pressable>
          {why && sf.drivers.map((d, i) => {
            const out = d.type === 'outflow' || d.type === 'inflow_dip';
            return (
              <Row key={i} style={{ justifyContent: 'space-between', paddingVertical: 8, borderBottomWidth: i < sf.drivers.length - 1 ? 1 : 0, borderColor: C.border }}>
                <Row style={{ gap: 8, flex: 1 }}>
                  <Ionicons name={d.type === 'outflow' ? 'arrow-up-circle' : d.type === 'inflow_dip' ? 'trending-down' : 'arrow-down-circle'} size={18} color={out ? C.danger : C.success} />
                  <Text style={{ color: C.text, flex: 1 }}>{labelL(d.label, lang)}</Text>
                </Row>
                <Text style={{ fontWeight: '800', color: out ? C.danger : C.success }}>{out ? '−' : '+'}{inr(d.amount)}</Text>
              </Row>
            );
          })}
          <Sub style={{ marginTop: 8, fontSize: 11 }}>{t('computed')}</Sub>
        </Card>
      ) : null}

      {sf && !plan && !result ? <Btn title={t('make_plan')} icon="sparkles" onPress={getPlan} loading={busy === 'plan'} /> : null}
      {err ? <Card tone="danger"><Sub>{err}</Sub></Card> : null}

      {plan ? (
        <View style={{ marginTop: 4 }}>
          <HeadL k="plan_title" style={{ marginBottom: 8 }} />
          {narrative ? (
            <Card tone="tint">
              <Text style={{ fontSize: 16, lineHeight: 24, color: C.navy, fontWeight: '600' }}>{lang === 'en' ? narrative.en : narrative.hi}</Text>
              {lang !== 'en' ? <Sub style={{ marginTop: 6 }}>{narrative.en}</Sub> : null}
              <Pressable onPress={() => playUrl(`/api/tts/stream?lang=${lang === 'en' ? 'en' : 'hi'}&text=${encodeURIComponent(lang === 'en' ? narrative.en : narrative.hi)}`)} style={{ marginTop: 10 }}>
                <Row style={{ gap: 6 }}><Ionicons name="volume-high" size={20} color={C.blue} /><Text style={{ color: C.blue, fontWeight: '800' }}>{t('hear_munimji')}</Text></Row>
              </Pressable>
            </Card>
          ) : null}
          {plan.plan.options.map((o) => {
            const on = sel.includes(o.action_id);
            return (
              <Pressable key={o.action_id} onPress={() => setSel(on ? sel.filter((x) => x !== o.action_id) : [...sel, o.action_id])}>
                <Card style={{ borderWidth: 2, borderColor: on ? C.blue : 'transparent' }}>
                  <Row style={{ gap: 12, alignItems: 'flex-start' }}>
                    <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: o.credit ? C.warnBg : C.tint, alignItems: 'center', justifyContent: 'center' }}>
                      <Ionicons name={ICON[o.kind]} size={20} color={o.credit ? '#9A6200' : C.navy} />
                    </View>
                    <View style={{ flex: 1 }}>
                      <Row style={{ justifyContent: 'space-between' }}>
                        <Pill tone={o.credit ? 'warn' : 'success'} text={o.credit ? t('loan') : t('no_loan')} />
                        <Text style={{ fontWeight: '900', color: C.success }}>+{inr(o.amount)}</Text>
                      </Row>
                      <Text style={{ fontWeight: '800', color: C.text, marginTop: 6 }}>{o.title}</Text>
                      <Sub style={{ marginTop: 2 }}>{o.subtitle}</Sub>
                      {o.impact ? <Text style={{ marginTop: 6, color: C.success, fontWeight: '800' }}>↳ {o.impact}</Text> : null}
                    </View>
                    <Ionicons name={on ? 'checkbox' : 'square-outline'} size={26} color={on ? C.blue : C.muted} />
                  </Row>
                </Card>
              </Pressable>
            );
          })}
          {plan.plan.credit_note ? (
            <Card tone="tint"><Row style={{ gap: 8, alignItems: 'flex-start' }}><Ionicons name="shield-checkmark" size={18} color={C.navy} /><Sub style={{ flex: 1, color: C.navy }}>{plan.plan.credit_note}</Sub></Row></Card>
          ) : null}
          <Btn title={t('haan_karo', { n: sel.length })} icon="checkmark-done" onPress={approve} loading={busy === 'approve'} disabled={!sel.length} />
          <Sub style={{ textAlign: 'center', marginTop: 8, fontSize: 12 }}>{t('approval_note')}</Sub>
        </View>
      ) : null}

      {result ? (
        <View>
          {result.results.map((r: any, i: number) => (
            <Card key={i} tone={r.ok ? undefined : 'danger'}>
              {r.kind === 'collect_udhaar' && r.ok ? (
                <>
                  <Row style={{ gap: 8 }}><Ionicons name="paper-plane" size={20} color={C.blue} /><H>{t('links_sent', { n: r.result.sent.length })}</H></Row>
                  {r.result.sent.map((l: any) => (
                    <Row key={l.link_id} style={{ justifyContent: 'space-between', paddingVertical: 6 }}>
                      <Text style={{ color: C.text }}>{l.customer}</Text>
                      <Row style={{ gap: 10 }}>
                        <Text style={{ fontWeight: '800' }}>{inr(l.amount)}</Text>
                        <Pressable onPress={() => Share.share({ message: l.message })}><Ionicons name="logo-whatsapp" size={22} color={C.success} /></Pressable>
                      </Row>
                    </Row>
                  ))}
                  <Sub style={{ marginTop: 4 }}>{t('links_note')}</Sub>
                </>
              ) : r.kind === 'split_supplier' && r.ok ? (
                <>
                  <Row style={{ gap: 8 }}><Ionicons name="swap-horizontal" size={20} color={C.blue} /><H>{r.result.payee}</H></Row>
                  <Sub style={{ marginTop: 4 }}>{inr(r.result.paid_on_due)} · {inr(r.result.deferred)} → {dayL(r.result.new_date, lang)}</Sub>
                  <Text style={{ marginTop: 6, color: C.text, fontStyle: 'italic' }}>“{r.result.supplier_message}”</Text>
                </>
              ) : (
                <><H>{r.kind}</H><Sub>{r.ok ? JSON.stringify(r.result).slice(0, 140) : r.error}</Sub></>
              )}
            </Card>
          ))}
          <Card tone={result.verify?.shortfall_after ? 'warn' : 'success'}>
            <Row style={{ gap: 8 }}>
              <Ionicons name={result.verify?.shortfall_after ? 'time' : 'checkmark-circle'} size={22} color={result.verify?.shortfall_after ? '#9A6200' : C.success} />
              <H style={{ flex: 1 }}>{result.verify?.shortfall_after ? t('gap_still', { x: inr(result.verify.shortfall_after.gap_likely) }) : t('gap_closed')}</H>
            </Row>
            <Sub style={{ marginTop: 4 }}>{t('counts_arrival')}</Sub>
          </Card>
        </View>
      ) : null}
    </ScrollView>
  );
}
