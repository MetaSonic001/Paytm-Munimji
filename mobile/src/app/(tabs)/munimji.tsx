import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import React, { useState } from 'react';
import { Pressable, ScrollView, Share, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, Plan } from '../../lib/api';
import { playUrl } from '../../lib/speaker';
import { useStore } from '../../lib/store';
import { C, HI_DAY, inr, shortDate } from '../../lib/theme';
import { ForecastChart } from '../../ui/ForecastChart';
import { Btn, Card, H, Pill, Row, Sub } from '../../ui/kit';

const ICON: Record<string, any> = { collect_udhaar: 'people', split_supplier: 'swap-horizontal', credit: 'card' };

export default function Munimji() {
  const insets = useSafeAreaInsets();
  const { forecast, refresh, setToast, resetKey } = useStore();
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

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12, paddingBottom: 40 }}>
      <Row style={{ justifyContent: 'space-between', marginBottom: 12 }}>
        <View>
          <Text style={{ fontSize: 24, fontWeight: '900', color: C.navy }}>Munimji</Text>
          <Sub>Next 14 days of your shop's money</Sub>
        </View>
        <Pill text={forecast ? `sees ${Math.round(forecast.coverage.score * 100)}%` : '...'} icon="eye" />
      </Row>

      {sf ? (
        <Card tone="danger">
          <Pill tone="danger" icon="warning" text={`${Math.round(sf.probability * 100)}% chance`} />
          <Text style={{ fontSize: 22, fontWeight: '900', color: C.text, marginTop: 8 }}>{HI_DAY[sf.weekday]} ko ~{inr(sf.gap_p50)} kam</Text>
          <Sub>{shortDate(sf.date)} · bad case {inr(sf.gap_p80)} · in {sf.days_away} days</Sub>
        </Card>
      ) : forecast ? (
        <Card tone="success">
          <Row style={{ gap: 8 }}><Ionicons name="shield-checkmark" size={22} color={C.success} /><H>No shortfall in 14 days</H></Row>
          <Sub style={{ marginTop: 4 }}>Lowest likely balance: {inr(Math.min(...forecast.days.map((d) => d.balance_p50)))}</Sub>
        </Card>
      ) : null}

      {forecast ? (
        <Card>
          <Row style={{ justifyContent: 'space-between', marginBottom: 6 }}>
            <H>Money in hand, day by day</H>
          </Row>
          <ForecastChart days={forecast.days} shortDate={sf?.date} />
          <Sub style={{ marginTop: 8, fontSize: 11 }}>
            Includes your bills, salary week, festivals and the Mumbai rain forecast.
          </Sub>
        </Card>
      ) : null}

      {sf ? (
        <Card>
          <Pressable onPress={() => setWhy(!why)}>
            <Row style={{ justifyContent: 'space-between' }}>
              <H>Kyun? (Why)</H>
              <Ionicons name={why ? 'chevron-up' : 'chevron-down'} size={20} color={C.muted} />
            </Row>
          </Pressable>
          {why && sf.drivers.map((d, i) => (
            <Row key={i} style={{ justifyContent: 'space-between', paddingVertical: 7, borderBottomWidth: i < sf.drivers.length - 1 ? 1 : 0, borderColor: C.border }}>
              <Row style={{ gap: 8, flex: 1 }}>
                <Ionicons name={d.type === 'outflow' ? 'arrow-up-circle' : d.type === 'inflow_dip' ? 'trending-down' : 'arrow-down-circle'} size={18}
                  color={d.type === 'outflow' || d.type === 'inflow_dip' ? C.danger : C.success} />
                <Text style={{ color: C.text, flex: 1 }}>{d.label}</Text>
              </Row>
              <Text style={{ fontWeight: '800', color: d.type === 'outflow' || d.type === 'inflow_dip' ? C.danger : C.success }}>
                {d.type === 'outflow' || d.type === 'inflow_dip' ? '−' : '+'}{inr(d.amount)}
              </Text>
            </Row>
          ))}
          <Sub style={{ marginTop: 8, fontSize: 11 }}>Every number here is computed, not written by AI.</Sub>
        </Card>
      ) : null}

      {sf && !plan && !result ? <Btn title="Make a plan" icon="sparkles" onPress={getPlan} loading={busy === 'plan'} /> : null}
      {err ? <Card tone="danger"><Sub>{err}</Sub></Card> : null}

      {plan ? (
        <View style={{ marginTop: 4 }}>
          <H style={{ marginBottom: 8 }}>Munimji's plan</H>
          {plan.plan.narrative ? (
            <Card tone="tint">
              <Text style={{ fontSize: 16, lineHeight: 23, color: C.navy, fontWeight: '600' }}>{plan.plan.narrative.hi}</Text>
              <Sub style={{ marginTop: 6 }}>{plan.plan.narrative.en}</Sub>
              <Pressable onPress={() => playUrl(`/api/tts/stream?lang=hi&text=${encodeURIComponent(plan.plan.narrative!.hi)}`)} style={{ marginTop: 8 }}>
                <Row style={{ gap: 6 }}><Ionicons name="volume-high" size={18} color={C.blue} /><Text style={{ color: C.blue, fontWeight: '800' }}>Munimji se suniye</Text></Row>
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
                        <Pill tone={o.credit ? 'warn' : 'success'} text={o.credit ? 'LOAN' : 'NO LOAN'} />
                        <Text style={{ fontWeight: '900', color: C.success }}>+{inr(o.amount)}</Text>
                      </Row>
                      <Text style={{ fontWeight: '800', color: C.text, marginTop: 6 }}>{o.title}</Text>
                      <Sub style={{ marginTop: 2 }}>{o.subtitle}</Sub>
                      {o.impact ? <Text style={{ marginTop: 6, color: C.success, fontWeight: '800' }}>↳ {o.impact}</Text> : null}
                    </View>
                    <Ionicons name={on ? 'checkbox' : 'square-outline'} size={24} color={on ? C.blue : C.muted} />
                  </Row>
                </Card>
              </Pressable>
            );
          })}
          {plan.plan.credit_note ? (
            <Card tone="tint"><Row style={{ gap: 8, alignItems: 'flex-start' }}><Ionicons name="shield-checkmark" size={18} color={C.navy} /><Sub style={{ flex: 1, color: C.navy }}>{plan.plan.credit_note}</Sub></Row></Card>
          ) : null}
          <Btn title={`Haan, karo (${sel.length})`} icon="checkmark-done" onPress={approve} loading={busy === 'approve'} disabled={!sel.length} />
          <Sub style={{ textAlign: 'center', marginTop: 8, fontSize: 11 }}>Nothing happens without your approval (rule R1).</Sub>
        </View>
      ) : null}

      {result ? (
        <View>
          {result.results.map((r: any, i: number) => (
            <Card key={i} tone={r.ok ? undefined : 'danger'}>
              {r.kind === 'collect_udhaar' && r.ok ? (
                <>
                  <Row style={{ gap: 8 }}><Ionicons name="paper-plane" size={20} color={C.blue} /><H>Payment links sent · {r.result.sent.length}</H></Row>
                  {r.result.sent.map((l: any) => (
                    <Row key={l.link_id} style={{ justifyContent: 'space-between', paddingVertical: 6 }}>
                      <Text style={{ color: C.text }}>{l.customer}</Text>
                      <Row style={{ gap: 10 }}>
                        <Text style={{ fontWeight: '800' }}>{inr(l.amount)}</Text>
                        <Pressable onPress={() => Share.share({ message: l.message })}><Ionicons name="logo-whatsapp" size={20} color={C.success} /></Pressable>
                      </Row>
                    </Row>
                  ))}
                  <Sub style={{ marginTop: 4 }}>Sent politely in your shop's name. Quiet hours 7 pm–8 am respected.</Sub>
                </>
              ) : r.kind === 'split_supplier' && r.ok ? (
                <>
                  <Row style={{ gap: 8 }}><Ionicons name="swap-horizontal" size={20} color={C.blue} /><H>{r.result.payee}</H></Row>
                  <Sub style={{ marginTop: 4 }}>{inr(r.result.paid_on_due)} on due date · {inr(r.result.deferred)} on {shortDate(r.result.new_date)}</Sub>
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
              <H>{result.verify?.shortfall_after ? `Links sent · gap still ${inr(result.verify.shortfall_after.gap_likely)} until customers pay` : 'Gap closed: Thursday is safe'}</H>
            </Row>
            <Sub style={{ marginTop: 4 }}>Munimji counts money only when it actually arrives. Watch the gap shrink as each customer pays.</Sub>
          </Card>
        </View>
      ) : null}
    </ScrollView>
  );
}
