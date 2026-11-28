import { Ionicons } from '@expo/vector-icons';
import {
  AudioModule, RecordingPresets, setAudioModeAsync, useAudioRecorder, useAudioRecorderState,
} from 'expo-audio';
import * as Haptics from 'expo-haptics';
import React, { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api } from '../../lib/api';
import { playUrl } from '../../lib/speaker';
import { useStore } from '../../lib/store';
import { C, shadow } from '../../lib/theme';
import { Pill, Row, Sub } from '../../ui/kit';
import { Locked } from '../../ui/Locked';
import { Title } from '../../ui/Suniye';

type Msg = { who: 'me' | 'munim'; text: string; sub?: string; audio?: string | null; meta?: string };
const CHIPS = [
  'Guruvaar ko kitna kam padega?',
  'Aaj 4200 cash aaya, 1500 doodhwale ko diya',
  'Sabse zyada udhaar kiska baaki hai?',
  'Chhota loan lun toh kitna byaaj lagega?',
  'मुनीमजी, इस हफ्ते का हिसाब बताओ',
  'Munimji, koi salah do',
];

export default function Bolo() {
  const insets = useSafeAreaInsets();
  const { refresh, lang, activated } = useStore();
  const rec = useAudioRecorder({ ...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true });
  const st = useAudioRecorderState(rec, 100);
  // tap-to-talk with automatic end-of-turn detection (or tap again to stop)
  const vad = useRef({ start: 0, lastVoice: 0, spoke: false, floor: -60 });
  const [msgs, setMsgs] = useState<Msg[]>([
    { who: 'munim', text: 'नमस्ते राहुल जी! मैं मुनीमजी हूँ। बटन दबाकर बोलिए: हिंदी, मराठी या English।', sub: 'Tap the mic and speak; I reply when you stop. Ask about money, udhaar, payments, loans or advice.' },
  ]);
  const [busy, setBusy] = useState(false);
  const [text, setText] = useState('');
  const scroll = useRef<any>(null);

  const push = (m: Msg) => { setMsgs((x) => [...x, m]); setTimeout(() => scroll.current?.scrollToEnd({ animated: true }), 50); };

  const handle = async (p: Promise<any>, typed?: string) => {
    setBusy(true);
    try {
      const r = await p;
      if (!typed) push({ who: 'me', text: r.transcript, sub: r.english && r.english !== r.transcript ? `EN: ${r.english}` : undefined });
      const t = r.timings || {};
      push({ who: 'munim', text: r.reply, sub: r.reply !== r.reply_en ? r.reply_en : undefined, audio: r.audio_url,
        meta: `${t.total_ms ?? '?'} ms · tools: ${(r.tools || []).join(', ') || 'none'}` });
      await playUrl(r.audio_url);
      refresh();
    } catch (e: any) {
      push({ who: 'munim', text: e.message?.includes('GROQ') ? 'Voice needs the GROQ_API_KEY in .env on the server.' : `Sorry: ${e.message}` });
    } finally { setBusy(false); }
  };

  const start = async () => {
    const perm = await AudioModule.requestRecordingPermissionsAsync();
    if (!perm.granted) return push({ who: 'munim', text: 'Microphone permission needed.' });
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    await rec.prepareToRecordAsync();
    vad.current = { start: Date.now(), lastVoice: Date.now(), spoke: false, floor: -60 };
    rec.record();
  };
  // end-of-turn: after speech, ~1.2 s of quiet stops automatically; 6 s of nothing cancels; 15 s max
  useEffect(() => {
    if (!st.isRecording) return;
    const v = vad.current, now = Date.now(), m = st.metering ?? -160;
    if (now - v.start < 350) { v.floor = Math.max(v.floor, m); return; }
    const thr = Math.min(-25, Math.max(v.floor + 12, -45));
    if (m > thr) { v.spoke = true; v.lastVoice = now; }
    if ((v.spoke && now - v.lastVoice > 1200) || (!v.spoke && now - v.start > 6000) || now - v.start > 15000) stop();
  }, [st.metering, st.isRecording]);
  const stopping = useRef(false);
  const stop = async () => {
    if (!rec.isRecording || stopping.current) return;
    stopping.current = true;
    const spoke = vad.current.spoke || Date.now() - vad.current.start < 6000;
    await rec.stop();
    stopping.current = false;
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
    if (rec.uri && spoke) handle(api.voice(rec.uri, lang));
  };
  const toggle = () => (st.isRecording ? stop() : start());
  const send = (t: string) => { if (!t.trim()) return; push({ who: 'me', text: t }); setText(''); handle(api.ask(t, lang), t); };

  if (!activated) {
    return (
      <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 16, paddingTop: insets.top + 12 }}>
        <Title k="tab_bolo" />
        <View style={{ height: 12 }} />
        <Locked k="lock_bolo" icon="mic" />
      </ScrollView>
    );
  }
  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: C.bg }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <View style={{ paddingTop: insets.top + 12, paddingHorizontal: 16, paddingBottom: 8, backgroundColor: C.navy }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <View><Text style={{ fontSize: 22, fontWeight: '900', color: C.white }}>Bolo Munimji</Text>
            <Text style={{ color: '#BFE9FB' }}>बोलो · बोला · Speak in your language</Text></View>
          <Pill tone="navy" icon="flash" text="Whisper · rules · Edge TTS" />
        </Row>
      </View>
      <ScrollView ref={scroll} contentContainerStyle={{ padding: 16, paddingBottom: 20 }}>
        {msgs.map((m, i) => (
          <View key={i} style={{ alignSelf: m.who === 'me' ? 'flex-end' : 'flex-start', maxWidth: '86%', marginBottom: 10 }}>
            <View style={[{ backgroundColor: m.who === 'me' ? C.blue : C.white, borderRadius: 16, padding: 12,
              borderBottomRightRadius: m.who === 'me' ? 4 : 16, borderBottomLeftRadius: m.who === 'me' ? 16 : 4 }, shadow]}>
              <Text style={{ color: m.who === 'me' ? C.white : C.text, fontSize: 16, lineHeight: 22 }}>{m.text}</Text>
              {m.sub ? <Text style={{ color: m.who === 'me' ? '#E6F8FE' : C.muted, fontSize: 12, marginTop: 6 }}>{m.sub}</Text> : null}
              {m.audio ? (
                <Pressable onPress={() => playUrl(m.audio)} style={{ marginTop: 6 }}>
                  <Row style={{ gap: 4 }}><Ionicons name="volume-high" size={16} color={C.blue} /><Text style={{ color: C.blue, fontWeight: '700' }}>Play again</Text></Row>
                </Pressable>
              ) : null}
            </View>
            {m.meta ? <Text style={{ fontSize: 10, color: '#9AA8B8', marginTop: 3 }}>{m.meta}</Text> : null}
          </View>
        ))}
        {busy ? <Row style={{ gap: 8 }}><ActivityIndicator color={C.blue} /><Sub>Munimji soch rahe hain…</Sub></Row> : null}
      </ScrollView>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ maxHeight: 44 }} contentContainerStyle={{ paddingHorizontal: 12, gap: 8 }}>
        {CHIPS.map((c) => (
          <Pressable key={c} onPress={() => send(c)} style={{ backgroundColor: C.tint, borderRadius: 999, paddingHorizontal: 12, height: 34, justifyContent: 'center' }}>
            <Text style={{ color: C.navy, fontWeight: '600' }}>{c}</Text>
          </Pressable>
        ))}
      </ScrollView>
      <View style={{ padding: 12, paddingBottom: 12, alignItems: 'center' }}>
        <Pressable onPress={toggle} disabled={busy}
          style={({ pressed }) => [{ width: 84, height: 84, borderRadius: 42, alignItems: 'center', justifyContent: 'center',
            backgroundColor: st.isRecording ? C.danger : C.blue, transform: [{ scale: pressed ? 1.08 : 1 }] }, shadow]}>
          <Ionicons name={st.isRecording ? 'radio-button-on' : 'mic'} size={38} color={C.white} />
        </Pressable>
        <Sub style={{ marginTop: 6 }}>{st.isRecording ? 'Sun raha hoon… bolna band karte hi jawab' : 'Tap karke boliye · “Suno Munimji, …”'}</Sub>
        <Row style={{ gap: 8, marginTop: 10, width: '100%' }}>
          <TextInput value={text} onChangeText={setText} placeholder="Ya type kijiye…" placeholderTextColor="#9AA8B8" onSubmitEditing={() => send(text)}
            style={{ flex: 1, height: 44, backgroundColor: C.white, borderRadius: 12, paddingHorizontal: 12, borderWidth: 1, borderColor: C.border, color: C.text }} />
          <Pressable onPress={() => send(text)} style={{ width: 44, height: 44, borderRadius: 12, backgroundColor: C.navy, alignItems: 'center', justifyContent: 'center' }}>
            <Ionicons name="send" size={18} color={C.white} />
          </Pressable>
        </Row>
      </View>
    </KeyboardAvoidingView>
  );
}
