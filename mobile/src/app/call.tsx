import { Ionicons } from '@expo/vector-icons';
import { AudioModule, createAudioPlayer, RecordingPresets, setAudioModeAsync, useAudioRecorder, useAudioRecorderState } from 'expo-audio';
import * as Haptics from 'expo-haptics';
import { router, useLocalSearchParams } from 'expo-router';
import React, { useEffect, useRef, useState } from 'react';
import { Pressable, ScrollView, Text, Vibration, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { abs, api } from '../lib/api';
import { stopAudio } from '../lib/speaker';
import { C } from '../lib/theme';

// Munimji calls Rahul on his own phone (or Rahul calls the Munimji helpline). Same call engine as the laptop /calls page
// and the Twilio line: each turn = native mic recording -> /api/calls/{id}/turn (Whisper -> agent -> guardrails) -> reply audio.
type Phase = 'ringing' | 'connecting' | 'listening' | 'thinking' | 'speaking' | 'ended';
type Line = { who: 'munim' | 'me' | 'sys'; text: string };

function play(url?: string | null): Promise<void> {
  return new Promise(async (resolve) => {
    const u = abs(url);
    if (!u) return resolve();
    try {
      stopAudio();
      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
      const p = createAudioPlayer(u);
      let done = false;
      const fin = () => { if (!done) { done = true; try { p.release(); } catch {} resolve(); } };
      p.addListener('playbackStatusUpdate', (st: any) => { if (st?.didJustFinish) fin(); });
      p.play();
      setTimeout(fin, 45000);   // safety
    } catch { resolve(); }
  });
}

export default function CallScreen() {
  const insets = useSafeAreaInsets();
  const { id, inbound, reason } = useLocalSearchParams<{ id: string; inbound?: string; reason?: string }>();
  const cid = Number(id);
  const [phase, setPhase] = useState<Phase>(inbound ? 'connecting' : 'ringing');
  const [lines, setLines] = useState<Line[]>([]);
  const [secs, setSecs] = useState(0);
  const [hands, setHands] = useState(true);
  const rec = useAudioRecorder({ ...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true });
  const st = useAudioRecorderState(rec, 100);
  const vad = useRef({ start: 0, lastVoice: 0, spoke: false, floor: -60 });
  const phaseRef = useRef<Phase>(phase); phaseRef.current = phase;
  const scroll = useRef<any>(null);
  const alive = useRef(true);

  const add = (l: Line) => { setLines((x) => [...x, l]); setTimeout(() => scroll.current?.scrollToEnd({ animated: true }), 60); };

  useEffect(() => {
    if (phase === 'ringing') Vibration.vibrate([0, 900, 700], true);
    else Vibration.cancel();
  }, [phase]);
  useEffect(() => {
    if (inbound) answer();
    return () => { alive.current = false; Vibration.cancel(); stopAudio(); try { rec.stop(); } catch {} };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (phase === 'ringing' || phase === 'ended') return;
    const t = setInterval(() => setSecs((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [phase]);

  const listen = async () => {
    if (!alive.current || phaseRef.current === 'ended') return;
    if (!hands) { setPhase('listening'); return; }
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
    await rec.prepareToRecordAsync();
    vad.current = { start: Date.now(), lastVoice: Date.now(), spoke: false, floor: -60 };
    rec.record();
    setPhase('listening');
  };

  // end of turn: ~1.1 s of quiet after speech; 12 s of nothing -> keep listening (restart), 25 s max per turn
  useEffect(() => {
    if (!st.isRecording || phaseRef.current !== 'listening') return;
    const v = vad.current, now = Date.now(), m = st.metering ?? -160;
    if (now - v.start < 400) { v.floor = Math.max(v.floor, m); return; }
    const thr = Math.min(-25, Math.max(v.floor + 12, -45));
    if (m > thr) { v.spoke = true; v.lastVoice = now; }
    if ((v.spoke && now - v.lastVoice > 1100) || now - v.start > 25000) finishTurn();
    else if (!v.spoke && now - v.start > 12000) { rec.stop().then(listen); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [st.metering, st.isRecording]);

  const busyTurn = useRef(false);
  const finishTurn = async () => {
    if (busyTurn.current || !rec.isRecording) return;
    busyTurn.current = true;
    setPhase('thinking');
    await rec.stop();
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    const uri = rec.uri;
    try {
      if (!uri) throw new Error('no audio');
      const r = await api.callTurn(cid, uri);
      add({ who: 'me', text: r.heard });
      if (r.say) add({ who: 'munim', text: r.say });
      for (const a of r.turn?.actions || []) if (a.note) add({ who: 'sys', text: (a.ok ? '✓ ' : '⏸ ') + a.note });
      setPhase('speaking');
      await play(r.audio_url);
      busyTurn.current = false;
      if (r.end) { setPhase('ended'); return; }
      listen();
    } catch (e: any) {
      busyTurn.current = false;
      if (String(e.message).includes('hear') || String(e.message).includes('short')) { listen(); return; }
      add({ who: 'sys', text: `Line issue: ${e.message}` }); listen();
    }
  };

  const answer = async () => {
    Vibration.cancel();
    setPhase('connecting');
    const perm = await AudioModule.requestRecordingPermissionsAsync();
    if (!perm.granted) { add({ who: 'sys', text: 'Microphone permission needed.' }); return; }
    try {
      const v = await api.callStart(cid);
      const first = (v.turns || []).filter((t: any) => t.role === 'agent').slice(-1)[0];
      if (first) add({ who: 'munim', text: first.text });
      setPhase('speaking');
      await play(first?.audio_url);
      listen();
    } catch (e: any) { add({ who: 'sys', text: e.message }); setPhase('ended'); }
  };
  const decline = async () => { Vibration.cancel(); await api.callDecline(cid).catch(() => {}); router.back(); };
  const hangup = async () => {
    alive.current = false; stopAudio();
    try { if (rec.isRecording) await rec.stop(); } catch {}
    await api.callEnd(cid).catch(() => {});
    setPhase('ended');
    setTimeout(() => router.back(), 900);
  };
  const tapMic = () => { if (phase === 'listening' && st.isRecording) finishTurn(); else if (phase === 'listening') { setHands(true); listen(); } };

  const mm = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}`;
  const status = { ringing: inbound ? 'Calling…' : 'Incoming call', connecting: 'Connecting…', listening: st.isRecording ? 'Listening… speak now' : 'Tap the mic to talk',
    thinking: 'Munimji is thinking…', speaking: 'Munimji is speaking', ended: 'Call ended' }[phase];
  const level = Math.max(0, Math.min(1, ((st.metering ?? -60) + 60) / 50));

  return (
    <View style={{ flex: 1, backgroundColor: '#0B1F3A', paddingTop: insets.top + 24, paddingBottom: insets.bottom + 24 }}>
      <View style={{ alignItems: 'center' }}>
        <Text style={{ color: '#BFE9FB', fontSize: 13, fontWeight: '700', letterSpacing: 1 }}>{inbound ? 'MUNIMJI HELPLINE' : 'PAYTM · MUNIMJI'}</Text>
        <View style={{ width: 96, height: 96, borderRadius: 48, backgroundColor: C.blue, alignItems: 'center', justifyContent: 'center', marginTop: 18,
          borderWidth: phase === 'speaking' ? 6 : phase === 'listening' ? 2 + level * 10 : 0, borderColor: phase === 'speaking' ? '#00BAF288' : '#12A15088' }}>
          <Text style={{ fontSize: 40 }}>🤖</Text>
        </View>
        <Text style={{ color: 'white', fontSize: 28, fontWeight: '900', marginTop: 14 }}>Munimji</Text>
        <Text style={{ color: '#BFE9FB', marginTop: 4 }}>{reason || (inbound ? 'Your shop assistant' : 'Weekly hisaab · Rahul General Stores')}</Text>
        <Text style={{ color: 'white', marginTop: 10, fontSize: 15 }}>{phase === 'ringing' ? status : `${status} · ${mm}`}</Text>
      </View>

      <ScrollView ref={scroll} style={{ flex: 1, marginTop: 18 }} contentContainerStyle={{ paddingHorizontal: 18, paddingBottom: 10 }}>
        {lines.map((l, i) => (
          <View key={i} style={{ alignSelf: l.who === 'me' ? 'flex-end' : l.who === 'sys' ? 'center' : 'flex-start', maxWidth: '88%', marginBottom: 8,
            backgroundColor: l.who === 'me' ? '#1E3A5F' : l.who === 'sys' ? '#12A15033' : '#FFFFFF14', borderRadius: 14, paddingHorizontal: 12, paddingVertical: 8 }}>
            <Text style={{ color: l.who === 'sys' ? '#9FE6BE' : 'white', fontSize: l.who === 'sys' ? 12 : 15, lineHeight: 21 }}>{l.text}</Text>
          </View>
        ))}
      </ScrollView>

      {phase === 'ringing' ? (
        <View style={{ flexDirection: 'row', justifyContent: 'space-around', paddingHorizontal: 30 }}>
          <View style={{ alignItems: 'center' }}>
            <Pressable onPress={decline} style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: C.danger, alignItems: 'center', justifyContent: 'center' }}>
              <Ionicons name="call" size={30} color="white" style={{ transform: [{ rotate: '135deg' }] }} /></Pressable>
            <Text style={{ color: 'white', marginTop: 8 }}>Decline</Text>
          </View>
          <View style={{ alignItems: 'center' }}>
            <Pressable onPress={answer} style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: C.success, alignItems: 'center', justifyContent: 'center' }}>
              <Ionicons name="call" size={30} color="white" /></Pressable>
            <Text style={{ color: 'white', marginTop: 8 }}>Answer</Text>
          </View>
        </View>
      ) : phase === 'ended' ? (
        <Pressable onPress={() => router.back()} style={{ alignSelf: 'center', paddingHorizontal: 28, height: 50, borderRadius: 25, backgroundColor: '#FFFFFF22', justifyContent: 'center' }}>
          <Text style={{ color: 'white', fontWeight: '800' }}>Close</Text></Pressable>
      ) : (
        <View style={{ flexDirection: 'row', justifyContent: 'space-around', alignItems: 'center', paddingHorizontal: 30 }}>
          <View style={{ alignItems: 'center' }}>
            <Pressable onPress={tapMic} style={{ width: 64, height: 64, borderRadius: 32, backgroundColor: st.isRecording ? C.success : '#FFFFFF22', alignItems: 'center', justifyContent: 'center' }}>
              <Ionicons name={st.isRecording ? 'mic' : 'mic-outline'} size={28} color="white" /></Pressable>
            <Text style={{ color: 'white', marginTop: 8, fontSize: 12 }}>{st.isRecording ? 'Tap = done' : 'Talk'}</Text>
          </View>
          <View style={{ alignItems: 'center' }}>
            <Pressable onPress={hangup} style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: C.danger, alignItems: 'center', justifyContent: 'center' }}>
              <Ionicons name="call" size={30} color="white" style={{ transform: [{ rotate: '135deg' }] }} /></Pressable>
            <Text style={{ color: 'white', marginTop: 8, fontSize: 12 }}>End</Text>
          </View>
        </View>
      )}
    </View>
  );
}
