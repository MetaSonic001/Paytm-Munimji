import { Ionicons } from '@expo/vector-icons';
import React, { useEffect, useRef } from 'react';
import { Animated, Text, View } from 'react-native';
import { LiveToday as LT } from '../lib/api';
import { weekdayFull } from '../lib/i18n';
import { C, inr } from '../lib/theme';
import { Card, Row } from './kit';
import { useT } from './Suniye';

const CH: Record<string, string> = { paytm: 'Paytm QR', other_upi: 'PhonePe QR', card: 'Card', cash: 'Cash' };

/** Today's collection, live: every QR payment, cash sale (once told), udhaar payment and expense as it happens. */
export function LiveTodayCard({ d, active }: { d: LT; active: boolean }) {
  const { t, lang } = useT();
  const pulse = useRef(new Animated.Value(1)).current;
  useEffect(() => {
    Animated.loop(Animated.sequence([Animated.timing(pulse, { toValue: 0.3, duration: 700, useNativeDriver: true }),
      Animated.timing(pulse, { toValue: 1, duration: 700, useNativeDriver: true })])).start();
  }, []);
  const label = (x: LT['txns'][number]) =>
    x.kind === 'udhaar_repay' ? `${x.payer} · ${t('udhaar_in')}` : x.kind === 'expense' ? (x.note || 'Expense') : x.app ? `${x.app} → ${CH[x.channel] ?? x.channel}` : CH[x.channel] ?? x.channel;
  return (
    <Card>
      <Row style={{ justifyContent: 'space-between' }}>
        <Row style={{ gap: 8 }}>
          <Text style={{ fontWeight: '800', color: C.text, fontSize: 16 }}>{t('live_today')}</Text>
          <Row style={{ gap: 4, backgroundColor: C.successBg, borderRadius: 999, paddingHorizontal: 7, paddingVertical: 2 }}>
            <Animated.View style={{ width: 7, height: 7, borderRadius: 4, backgroundColor: C.success, opacity: pulse }} />
            <Text style={{ color: C.success, fontWeight: '800', fontSize: 10 }}>{t('live')}</Text>
          </Row>
        </Row>
        <Text style={{ color: C.muted, fontSize: 12 }}>{t('n_sales', { n: d.count })}</Text>
      </Row>
      <Text key={d.sales} style={{ fontSize: 28, fontWeight: '900', color: C.text, marginTop: 4 }}>{inr(d.sales)}</Text>
      <Text style={{ fontSize: 12, color: C.muted }}>{t('expected_day', { d: weekdayFull(d.date, lang), x: inr(d.expected_today) })}</Text>
      {!active ? <Text style={{ fontSize: 12, color: C.navy, marginTop: 6 }}>{t('only_paytm_live')}</Text> : null}
      <View style={{ marginTop: 8 }}>
        {d.txns.slice(0, 4).map((x, i) => (
          <Row key={x.id} style={{ justifyContent: 'space-between', paddingVertical: 7, borderTopWidth: 1, borderColor: C.border }}>
            <Row style={{ gap: 8, flex: 1 }}>
              <Ionicons name={x.direction === 'out' ? 'arrow-up-circle' : 'arrow-down-circle'} size={18} color={x.direction === 'out' ? C.danger : C.success} />
              <Text style={{ color: C.text, flex: 1 }} numberOfLines={1}>{label(x)}</Text>
            </Row>
            <Text style={{ color: C.muted, fontSize: 12, marginRight: 10 }}>{x.time}</Text>
            <Text style={{ fontWeight: '800', color: x.direction === 'out' ? C.danger : C.success }}>{x.direction === 'out' ? '−' : '+'}{inr(x.amount)}</Text>
          </Row>
        ))}
      </View>
      {d.spent ? <Text style={{ fontSize: 12, color: C.muted, marginTop: 4 }}>{t('spent_today', { x: inr(d.spent) })}</Text> : null}
    </Card>
  );
}
