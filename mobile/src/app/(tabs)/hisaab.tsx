import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import React, { useState } from 'react';
import { Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { dayL, labelL, weekdayName } from '../../lib/i18n';
import { useStore } from '../../lib/store';
import { C, daysBetween, inr } from '../../lib/theme';
import { Delta, MixBar, SalesColumns, WeekdayBars } from '../../ui/charts';
import { Card, Row, Sub } from '../../ui/kit';
import { HeadL, SuniyeButton, Title, useT } from '../../ui/Suniye';

const PERIODS = [7, 30, 90];
const KIND_ICON: Record<string, any> = { rent: 'home', supplier: 'cube', salary: 'person', utility: 'flash', loan: 'card' };

/** Hisaab: the shop's numbers. Sales by channel, best days, payment mix, and what is due. */
export default function Hisaab() {
  const insets = useSafeAreaInsets();
  const { insights: ins, refresh, loading, activated, forecast } = useStore();
  const { t, lang } = useT();
  const [period, setPeriod] = useState(30);

  const s = ins?.series ?? [];
  const cur = s.slice(-period), prev = s.slice(-2 * period, -period);
  const sum = (a: typeof s) => a.reduce((x, d) => x + d.total, 0);
  const total = sum(cur), prevTotal = sum(prev);
  const chg = prev.length === cur.length && prevTotal ? ((total - prevTotal) / prevTotal) * 100 : null;
  const txns = cur.reduce((x, d) => x + d.paytm_txns, 0);
  const paytm = cur.reduce((x, d) => x + d.paytm, 0);
  const today = forecast?.today ?? ins?.as_of;
  const when = (dd: number | null) => (dd === 0 ? t('today') : dd === 1 ? t('tomorrow') : t('in_days', { n: dd ?? 0 }));

  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12, paddingBottom: 160 }}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={refresh} />}>
      <Title k="tab_hisaab" sub={ins ? t('h_sub', { d: dayL(ins.as_of, lang, false) }) : undefined}
        right={<View style={{ alignItems: 'flex-end', gap: 6 }}>
          <SuniyeButton screen="hisaab" extra={{ period }} />
          {activated ? <Pressable onPress={() => router.push('/salah')} style={{ flexDirection: 'row', alignItems: 'center', gap: 4, backgroundColor: C.tint, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 5 }}>
            <Ionicons name="bulb" size={14} color={C.navy} /><Text style={{ color: C.navy, fontWeight: '800', fontSize: 12 }}>{t('salah_pill')}</Text>
          </Pressable> : null}
        </View>} />

      <View style={{ flexDirection: 'row', backgroundColor: '#E6EDF4', borderRadius: 12, padding: 3, marginTop: 14, marginBottom: 12 }}>
        {PERIODS.map((k) => (
          <Pressable key={k} onPress={() => setPeriod(k)} style={{ flex: 1, paddingVertical: 9, borderRadius: 10, alignItems: 'center', backgroundColor: period === k ? C.white : 'transparent' }}>
            <Text style={{ fontWeight: '800', color: period === k ? C.navy : C.muted }}>{t('p_days', { n: k })}</Text>
          </Pressable>
        ))}
      </View>

      {!activated ? (
        <Pressable onPress={() => router.push('/onboard')}>
          <Card tone="tint">
            <Row style={{ gap: 10, alignItems: 'flex-start' }}>
              <Ionicons name="eye-outline" size={22} color={C.navy} />
              <Text style={{ flex: 1, color: C.navy, lineHeight: 20 }}>{t('qr_banner')}</Text>
            </Row>
          </Card>
        </Pressable>
      ) : null}
      {!ins ? <Card><Sub>{t('loading')}</Sub></Card> : (
        <>
          <Card>
            <Sub>{t('sales_last', { n: period })}{!ins.coverage.sources.aa_bank ? ` · ${t('qr_only_s')}` : ''}</Sub>
            <Row style={{ justifyContent: 'space-between', alignItems: 'flex-end', marginTop: 2, flexWrap: 'wrap', gap: 6 }}>
              <Text style={{ fontSize: 28, fontWeight: '900', color: C.text }}>{inr(total)}</Text>
              <Delta pct={chg} suffix={t('vs_prev', { n: period })} />
            </Row>
            <Row style={{ marginTop: 12, gap: 8 }}>
              <Tile label={t('per_day')} value={inr(cur.length ? total / cur.length : 0)} />
              <Tile label={t('paytm_pay')} value={txns.toLocaleString('en-IN')} />
              <Tile label={t('avg_bill')} value={inr(txns ? paytm / txns : 0)} />
            </Row>
            <View style={{ height: 1, backgroundColor: C.border, marginVertical: 14 }} />
            <SalesColumns data={ins.today ? [...cur, { date: ins.today.date, paytm: ins.today.by_channel.paytm, other: ins.today.by_channel.other, cash: ins.today.by_channel.cash, total: ins.today.sales, partial: true }] : cur} />
            {!activated ? <Sub style={{ marginTop: 8 }}>{t('qr_note')}</Sub> : null}
          </Card>

          <Card>
            <HeadL k="money_from" />
            <Sub style={{ marginBottom: 12 }}>{t('last30')}</Sub>
            <MixBar mix={ins.mix_30d} />
          </Card>

          <Card>
            <HeadL k="best_day" v={{ d: weekdayName(ins.kpis.best_weekday, lang) }} vEn={{ d: ins.kpis.best_weekday }} />
            <Sub style={{ marginBottom: 8, marginTop: 2 }}>
              {t('best_sub', { p: Math.round(ins.kpis.best_weekday_lift_pct ?? 0), s: weekdayName(ins.kpis.slow_weekday, lang) })}
            </Sub>
            <WeekdayBars data={ins.weekday_avg} />
            {ins.kpis.salary_week_lift_pct ? (
              <Row style={{ gap: 8, marginTop: 10, backgroundColor: C.successBg, borderRadius: 10, padding: 10 }}>
                <Ionicons name="wallet" size={16} color={C.success} />
                <Text style={{ flex: 1, color: C.text, fontSize: 13 }}>{t('salary_lift', { p: Math.round(ins.kpis.salary_week_lift_pct) })}</Text>
              </Row>
            ) : null}
          </Card>

          {activated ? <Card>
            <Row style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <HeadL k="due14" />
              <Text style={{ fontWeight: '900', color: C.text, fontSize: 16 }}>{inr(ins.upcoming_total)}</Text>
            </Row>
            {!ins.upcoming.length ? <Sub style={{ marginTop: 6 }}>{t('nothing_due')}</Sub> : null}
            {ins.upcoming.map((p, i) => {
              const dd = today ? daysBetween(today, p.due_date) : null;
              const soon = dd !== null && dd <= 3;
              return (
                <Row key={p.id} style={{ gap: 12, paddingVertical: 10, borderBottomWidth: i < ins.upcoming.length - 1 ? 1 : 0, borderColor: C.border }}>
                  <View style={{ width: 48, alignItems: 'center', borderRadius: 10, backgroundColor: soon ? C.dangerBg : C.tint, paddingVertical: 4 }}>
                    <Text style={{ fontSize: 10, fontWeight: '800', color: soon ? C.danger : C.navy }}>{dayL(p.due_date, lang).split(' ')[0].toUpperCase()}</Text>
                    <Text style={{ fontSize: 17, fontWeight: '900', color: C.text }}>{new Date(p.due_date + 'T00:00:00').getDate()}</Text>
                  </View>
                  <View style={{ flex: 1 }}>
                    <Row style={{ gap: 6 }}>
                      <Ionicons name={KIND_ICON[p.kind] ?? 'receipt'} size={14} color={C.muted} />
                      <Text style={{ fontWeight: '700', color: C.text, flex: 1 }} numberOfLines={1}>{labelL(p.payee, lang)}</Text>
                    </Row>
                    <Sub>{when(dd)}{p.flexible ? ` · ${t('can_split')}` : ''}{p.source === 'bill_scan' ? ` · ${t('from_bill')}` : ''}</Sub>
                  </View>
                  <Text style={{ fontWeight: '800', color: C.text }}>{inr(p.amount)}</Text>
                </Row>
              );
            })}
            {ins.daily_edi ? <Sub style={{ marginTop: 8 }}>{t('edi_line', { x: inr(ins.daily_edi), l: ins.edi_lender ?? '' })}</Sub> : null}
          </Card> : null}
        </>
      )}
    </ScrollView>
  );
}

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <View style={{ flex: 1, backgroundColor: C.bg, borderRadius: 10, padding: 10 }}>
      <Text style={{ fontSize: 11, color: C.muted }} numberOfLines={1}>{label}</Text>
      <Text style={{ fontWeight: '900', color: C.text, fontSize: 15, marginTop: 2 }}>{value}</Text>
    </View>
  );
}
