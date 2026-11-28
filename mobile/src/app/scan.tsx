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

export default function Scan() {
  const insets = useSafeAreaInsets();
  const { kind = 'khata' } = useLocalSearchParams<{ kind: string }>();
  const { refresh, setToast } = useStore();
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
      const r = await api.confirmScan(kind, data);
      const sf = r.forecast?.shortfall;
      setToast(isKhata ? { title: `${r.added} udhaar entries added`, body: 'Munimji can now collect them for you', tone: 'success' }
        : { title: 'Bill added to upcoming payments', body: sf ? `Heads-up: ${sf.weekday} may be short by ${inr(sf.gap_p50)}` : 'No shortfall', tone: sf ? 'warn' : 'success' });
      refresh(); router.back();
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const setEntry = (i: number, k: string, v: any) => setData({ ...data, entries: data.entries.map((e: any, j: number) => (j === i ? { ...e, [k]: v } : e)) });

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
            <Pill text={`OCR: ${res.engine}`} icon="scan" />
            <Pill text={res.method === 'llm' ? 'AI structured' : 'offline parser'} tone={res.method === 'llm' ? 'success' : 'warn'} />
            <Pill text={`${res.ocr_ms + res.structure_ms} ms`} icon="time" />
          </Row>
          {isKhata ? (
            <Card>
              <H style={{ marginBottom: 6 }}>Found {data.entries.filter((e: any) => e.type !== 'paid').length} open entries · please check</H>
              {data.entries.map((e: any, i: number) => (
                <Row key={i} style={{ paddingVertical: 8, borderBottomWidth: 1, borderColor: C.border, gap: 8, opacity: e.type === 'paid' ? 0.45 : 1 }}>
                  <View style={{ flex: 1 }}>
                    <Text style={{ fontWeight: '800', color: C.text }}>{e.name}</Text>
                    <Sub>{e.name_local ?? ''} {e.type === 'paid' ? '· already paid (struck off)' : ''}</Sub>
                  </View>
                  <TextInput value={String(e.amount)} keyboardType="number-pad" onChangeText={(v) => setEntry(i, 'amount', Number(v.replace(/\D/g, '')) || 0)}
                    style={{ width: 90, height: 40, borderRadius: 10, borderWidth: 1.5, borderColor: e.needs_review ? C.warn : C.border, textAlign: 'right', paddingHorizontal: 8, fontWeight: '800', color: C.text, backgroundColor: e.needs_review ? C.warnBg : C.white }} />
                </Row>
              ))}
              <Row style={{ justifyContent: 'space-between', marginTop: 10 }}>
                <Sub>Total open</Sub>
                <Text style={{ fontWeight: '900', fontSize: 18, color: C.navy }}>{inr(data.entries.filter((e: any) => e.type !== 'paid').reduce((a: number, b: any) => a + (b.amount || 0), 0))}</Text>
              </Row>
              {data.entries.some((e: any) => e.needs_review) ? <Sub style={{ marginTop: 6, color: '#9A6200' }}>Yellow boxes: Munimji is not sure. Please check.</Sub> : null}
            </Card>
          ) : (
            <Card>
              {[['Supplier', data.supplier], ['Invoice', data.invoice_no], ['Amount', inr(data.amount)], ['Due date', data.due_date], ['GSTIN', data.gstin]].map(([k, v]) => (
                <Row key={k} style={{ justifyContent: 'space-between', paddingVertical: 7, borderBottomWidth: 1, borderColor: C.border }}>
                  <Sub>{k}</Sub><Text style={{ fontWeight: '800', color: C.text }}>{v ?? '—'}</Text>
                </Row>
              ))}
            </Card>
          )}
          <Btn title={isKhata ? 'Sahi hai · Add to udhaar' : 'Sahi hai · Add to payments'} icon="checkmark" onPress={confirm} loading={busy} />
          <Btn title="Scan another" kind="ghost" style={{ marginTop: 8 }} onPress={() => { setImg(null); setRes(null); }} />
        </View>
      )}
    </ScrollView>
  );
}
