import { Ionicons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import { router, useLocalSearchParams } from 'expo-router';
import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Image, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { abs, api } from '../lib/api';
import { useStore } from '../lib/store';
import { C, inr, R } from '../lib/theme';
import { Btn, Card, H, Pill, Row, Sub } from '../ui/kit';
import { Locked } from '../ui/Locked';

export default function Scan() {
  const insets = useSafeAreaInsets();
  const { kind = 'khata' } = useLocalSearchParams<{ kind: string }>();
  const { refresh, setToast, activated } = useStore();
  const [samples, setSamples] = useState<{ kind: string; name: string; url: string }[]>([]);
  const [img, setImg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState<any>(null);
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const isKhata = kind === 'khata';

  useEffect(() => { api.samples().then((s) => setSamples(s.samples.filter((x) => x.kind === kind))).catch(() => {}); }, [kind]);

  const run = async (p: Promise<any>, preview: string) => {
    setImg(preview); setBusy(true); setErr(null); setRes(null);
    try { const r = await p; setRes(r); setData(r.data); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const camera = async (lib = false) => {
    const perm = lib ? await ImagePicker.requestMediaLibraryPermissionsAsync() : await ImagePicker.requestCameraPermissionsAsync();
    if (!perm.granted) return setErr('Permission needed');
    const r = lib ? await ImagePicker.launchImageLibraryAsync({ mediaTypes: ['images'], quality: 0.8 })
      : await ImagePicker.launchCameraAsync({ mediaTypes: ['images'], quality: 0.8 });
    if (!r.canceled) run(api.scanUpload(kind, r.assets[0].uri), r.assets[0].uri);
  };
  const confirm = async () => {
    setBusy(true);
    try {
      const payload = isKhata ? { ...data, entries: data.entries.filter((e: any) => !e.rejected) } : data;
      const r = await api.confirmScan(kind, payload);
      const sf = r.forecast?.shortfall;
      setToast(isKhata ? { title: `${r.added} udhaar entries added`, body: 'Munimji can now collect them for you', tone: 'success' }
        : r.already_known ? { title: 'Already in your payments', body: 'This bill was already on Munimji\'s list, so nothing was added twice.', tone: 'info' }
        : { title: 'Bill added to upcoming payments', body: sf ? `Heads-up: ${sf.weekday} may be short by ${inr(sf.gap_p50)}` : 'No shortfall', tone: sf ? 'warn' : 'success' });
      refresh(); router.back();
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const setEntry = (i: number, k: string, v: any) => setData({ ...data, entries: data.entries.map((e: any, j: number) => (j === i ? { ...e, [k]: v } : e)) });
  // Overcharged line: set it to qty x rate and lower the bill total by the same difference.
  const fixLine = (name: string) => {
    const items = data.items.map((it: any) => (it.name === name ? { ...it, amount: it.qty * it.rate } : it));
    const diff = data.items.find((it: any) => it.name === name).amount - items.find((it: any) => it.name === name).amount;
    const bad = (data.checks.bad_lines || []).filter((n: string) => n !== name);
    setData({ ...data, items, amount: data.amount - diff, corrected: [...(data.corrected || []), { item: name, by: diff }],
      checks: { ...data.checks, bad_lines: bad, lines_ok: bad.length === 0, items_sum: data.checks.items_sum - diff } });
  };
  const retake = () => { setImg(null); setRes(null); setData(null); setErr(null); };

  if (!activated) {
    return (
      <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 14 }}>
        <Pressable onPress={() => router.back()} hitSlop={10} style={{ alignSelf: 'flex-end' }}><Ionicons name="close" size={28} color={C.muted} /></Pressable>
        <Locked k="lock_scan" icon="camera" />
      </ScrollView>
    );
  }
  return (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12, paddingBottom: 40 }}>
      <Row style={{ justifyContent: 'space-between', marginBottom: 8 }}>
        <View>
          <Text style={{ fontSize: 24, fontWeight: '900', color: C.navy }}>{isKhata ? 'Scan udhaar khata' : 'Scan supplier bill'}</Text>
          <Sub>{isKhata ? 'Hindi / Marathi handwriting is fine' : 'Munimji reads amount and due date'}</Sub>
        </View>
        <Pressable onPress={() => router.back()}><Ionicons name="close" size={26} color={C.muted} /></Pressable>
      </Row>

      {!img && (
        <>
          <Row style={{ gap: 10, marginTop: 8 }}>
            <Btn title="Camera" icon="camera" onPress={() => camera(false)} style={{ flex: 1 }} />
            <Btn title="Gallery" icon="images" kind="secondary" onPress={() => camera(true)} style={{ flex: 1 }} />
          </Row>
          <H style={{ marginTop: 22, marginBottom: 8 }}>Or use Rahul's {isKhata ? 'notebook pages' : 'bills'}</H>
          <Row style={{ gap: 10, flexWrap: 'wrap' }}>
            {samples.map((smp) => (
              <Pressable key={smp.name} onPress={() => run(api.scanSample(kind, smp.name), abs(smp.url)!)} style={{ width: '48%' }}>
                <Image source={{ uri: abs(smp.url)! }} style={{ width: '100%', height: 190, borderRadius: R.md, backgroundColor: C.border }} resizeMode="cover" />
                <Text style={{ color: C.text, fontWeight: '700', marginTop: 4, fontSize: 12 }}>{smp.name.replace(/_/g, ' ')}</Text>
              </Pressable>
            ))}
          </Row>
        </>
      )}

      {img && (
        <Image source={{ uri: img }} style={{ width: '100%', height: 220, borderRadius: R.md, marginTop: 8, backgroundColor: C.border }} resizeMode="contain" />
      )}
      {busy && (
        <Card style={{ marginTop: 12 }}>
          <Row style={{ gap: 10 }}><ActivityIndicator color={C.blue} /><View><Text style={{ fontWeight: '800', color: C.text }}>Reading {isKhata ? 'handwriting' : 'bill'}…</Text>
            <Sub>OCR model → AI structuring → checks</Sub></View></Row>
        </Card>
      )}
      {err ? <Card tone="danger" style={{ marginTop: 12 }}><Sub>{err}</Sub><Btn title="Try again" kind="ghost" style={{ marginTop: 8 }} onPress={() => { setImg(null); setErr(null); }} /></Card> : null}

      {res && data && (
        <View style={{ marginTop: 12 }}>
          <Row style={{ gap: 6, marginBottom: 8, flexWrap: 'wrap' }}>
            <Pill text={res.method === 'two-reader' ? 'Read by 2 AI readers' : res.method === 'regex' ? 'Read offline' : 'Read by AI'} icon="scan" tone={res.method === 'regex' ? 'warn' : 'success'} />
            {!isKhata && data.checks ? <Pill text={data.checks.lines_ok && data.checks.sum_matches_total ? 'Totals add up' : 'Totals need a look'} icon="calculator" tone={data.checks.lines_ok && data.checks.sum_matches_total ? 'success' : 'warn'} /> : null}
            <Pill text={`${((res.ocr_ms + res.structure_ms) / 1000).toFixed(1)} s`} icon="time" />
          </Row>
          {isKhata ? (
            <Card>
              <H style={{ marginBottom: 2 }}>Found {data.entries.filter((e: any) => e.type !== 'paid').length} open entries</H>
              <Sub style={{ marginBottom: 6 }}>Is each line right? Tap ✓ to keep, ✕ to drop it. Tap a name or amount to correct it.</Sub>
              {data.entries.map((e: any, i: number) => (
                <Row key={i} style={{ paddingVertical: 8, borderBottomWidth: 1, borderColor: C.border, gap: 8, opacity: e.type === 'paid' || e.rejected ? 0.4 : 1 }}>
                  {e.type !== 'paid' ? (
                    <Pressable onPress={() => setEntry(i, 'rejected', !e.rejected)} hitSlop={8} accessibilityLabel={e.rejected ? 'Keep this line' : 'Drop this line'}>
                      <Ionicons name={e.rejected ? 'close-circle' : 'checkmark-circle'} size={26} color={e.rejected ? C.danger : C.success} />
                    </Pressable>
                  ) : <Ionicons name="remove-circle-outline" size={26} color={C.muted} />}
                  <View style={{ flex: 1 }}>
                    <TextInput value={e.name} onChangeText={(v) => setEntry(i, 'name', v)}
                      style={{ fontWeight: '800', color: C.text, fontSize: 15, paddingVertical: 2, paddingHorizontal: 6, borderRadius: 8, borderWidth: 1,
                        borderColor: e.name_matched || e.type === 'paid' ? 'transparent' : C.warn, backgroundColor: e.name_matched || e.type === 'paid' ? 'transparent' : C.warnBg }} />
                    <Sub style={{ paddingHorizontal: 6 }}>
                      {e.name_local ?? ''}{e.type === 'paid' ? ' · already paid (struck off)' : e.name_matched ? ' · matched to your customers' : ' · new or unclear name, please check'}
                    </Sub>
                    {e.note ? <Sub style={{ paddingHorizontal: 6, color: '#9A6200' }}>{e.note}</Sub> : null}
                  </View>
                  <TextInput value={String(e.amount)} keyboardType="number-pad" onChangeText={(v) => setEntry(i, 'amount', Number(v.replace(/\D/g, '')) || 0)}
                    style={{ width: 90, height: 40, borderRadius: 10, borderWidth: 1.5, borderColor: e.needs_review ? C.warn : C.border, textAlign: 'right', paddingHorizontal: 8, fontWeight: '800', color: C.text, backgroundColor: e.needs_review ? C.warnBg : C.white }} />
                </Row>
              ))}
              <Row style={{ justifyContent: 'space-between', marginTop: 10 }}>
                <Sub>Total open (lines you kept)</Sub>
                <Text style={{ fontWeight: '900', fontSize: 18, color: C.navy }}>{inr(data.entries.filter((e: any) => e.type !== 'paid' && !e.rejected).reduce((a: number, b: any) => a + (b.amount || 0), 0))}</Text>
              </Row>
              {data.balance_check ? (
                <Row style={{ gap: 6, marginTop: 6 }}>
                  <Ionicons name={data.balance_check.ok ? 'checkmark-circle' : 'alert-circle'} size={16} color={data.balance_check.ok ? C.success : C.warn} />
                  <Sub style={{ flex: 1 }}>{data.balance_check.ok
                    ? `Matches the balance written on the page (${inr(data.balance_check.written)})${data.balance_check.corrected ? `, after fixing one amount that was hard to read` : ''}.`
                    : `Rows add up to ${inr(data.balance_check.rows_total)}, but the page says ${inr(data.balance_check.written)}. Please check the amounts.`}</Sub>
                </Row>
              ) : null}
              {data.entries.some((e: any) => e.needs_review || (!e.name_matched && e.type !== 'paid')) ? <Sub style={{ marginTop: 6, color: '#9A6200' }}>Yellow boxes: Munimji is not sure. Tap to correct.</Sub> : null}
            </Card>
          ) : (
            <Card>
              {[['Supplier', data.supplier], ['Invoice no.', data.invoice_no], ['Bill amount', inr(data.amount)]].map(([k, v]) => (
                <Row key={k} style={{ justifyContent: 'space-between', paddingVertical: 7, borderBottomWidth: 1, borderColor: C.border }}>
                  <Sub>{k}</Sub><Text style={{ fontWeight: '800', color: C.text }}>{v ?? '—'}</Text>
                </Row>
              ))}
              <Row style={{ justifyContent: 'space-between', paddingVertical: 7, borderBottomWidth: 1, borderColor: C.border }}>
                <Sub>Pay by</Sub>
                <TextInput value={data.due_date ?? ''} onChangeText={(v) => setData({ ...data, due_date: v, due_date_assumed: false })} placeholder="YYYY-MM-DD"
                  style={{ fontWeight: '800', color: C.text, textAlign: 'right', minWidth: 110, paddingHorizontal: 6, borderRadius: 8, borderWidth: 1,
                    borderColor: data.due_date_assumed ? C.warn : 'transparent', backgroundColor: data.due_date_assumed ? C.warnBg : 'transparent' }} />
              </Row>
              {data.due_date_assumed ? <Sub style={{ marginTop: 6, color: '#9A6200' }}>No due date on the bill, so Munimji assumed 5 days of supplier credit. Change it if needed.</Sub> : null}
              {data.items?.length ? (
                <View style={{ marginTop: 10 }}>
                  <Sub style={{ marginBottom: 4 }}>{data.items.length} items</Sub>
                  {data.items.map((it: any, k: number) => (
                    <View key={k} style={{ paddingVertical: 4 }}>
                      <Row style={{ justifyContent: 'space-between' }}>
                        <Text style={{ color: (data.checks?.bad_lines || []).includes(it.name) ? C.danger : C.text, flex: 1, fontWeight: (data.checks?.bad_lines || []).includes(it.name) ? '800' : '400' }} numberOfLines={1}>{it.name}</Text>
                        <Text style={{ color: C.muted, width: 80, textAlign: 'right' }}>{it.qty} × {it.rate}</Text>
                        <Text style={{ color: (data.checks?.bad_lines || []).includes(it.name) ? C.danger : C.text, fontWeight: '700', width: 72, textAlign: 'right' }}>{inr(it.amount)}</Text>
                      </Row>
                      {(data.checks?.bad_lines || []).includes(it.name) ? (
                        <Pressable onPress={() => fixLine(it.name)} style={{ alignSelf: 'flex-end', marginTop: 4, paddingHorizontal: 10, paddingVertical: 5, borderRadius: 8, backgroundColor: C.warnBg }}>
                          <Text style={{ color: '#9A6200', fontWeight: '800', fontSize: 12 }}>Correct to {inr(it.qty * it.rate)} (pay {inr(it.amount - it.qty * it.rate)} less)</Text>
                        </Pressable>
                      ) : null}
                    </View>
                  ))}
                  {data.checks ? (
                    <Row style={{ gap: 6, marginTop: 6 }}>
                      <Ionicons name={data.checks.lines_ok && data.checks.sum_matches_total ? 'checkmark-circle' : 'alert-circle'} size={16} color={data.checks.lines_ok && data.checks.sum_matches_total ? C.success : C.warn} />
                      <Sub style={{ flex: 1 }}>{data.checks.lines_ok && data.checks.sum_matches_total
                        ? `Every line (qty × rate) adds up${data.checks.tax ? `, plus ${inr(data.checks.tax)} GST` : ''} to ${inr(data.amount)}.`
                        : data.checks.bad_lines?.length
                          ? data.items.filter((it: any) => data.checks.bad_lines.includes(it.name)).map((it: any) =>
                              `${it.name}: ${it.qty} × ${it.rate} = ${inr(it.qty * it.rate)}, but the bill says ${inr(it.amount)} (${inr(Math.abs(it.amount - it.qty * it.rate))} ${it.amount > it.qty * it.rate ? 'extra' : 'less'}).`).join(' ')
                          : `Items add up to ${inr(data.checks.items_sum)}, but the bill says ${inr(data.amount)}.`}</Sub>
                    </Row>
                  ) : null}
                </View>
              ) : null}
            </Card>
          )}
          <Btn title={isKhata ? 'Sahi hai · Add to udhaar' : 'Sahi hai · Add to payments'} icon="checkmark" onPress={confirm} loading={busy} />
          {!isKhata && data.corrected?.length ? <Sub style={{ textAlign: 'center', marginTop: 8, color: C.success }}>Corrected: you will pay {inr(data.corrected.reduce((a: number, c: any) => a + c.by, 0))} less. Munimji can message the supplier.</Sub> : null}
          <Btn title="Galat hai · Scan again" icon="camera-reverse" kind="ghost" style={{ marginTop: 8 }} onPress={retake} />
        </View>
      )}
    </ScrollView>
  );
}
