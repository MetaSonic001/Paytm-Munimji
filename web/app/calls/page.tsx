"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { abs, API, get, inr, post, useEvents, Wordmark } from "@/lib/api";

// Munimji voice calls, run from this laptop: browser mic + speaker -> /api/calls/{id}/turn (Whisper STT -> agent ->
// guardrails -> actions -> TTS). The same agent answers real phone lines through Twilio (backend/app/telephony.py).

type Turn = { id: number; role: "agent" | "party" | "system"; text: string; text_en?: string; audio_url?: string; ms?: any; tokens?: number; actions?: any[]; guard?: any[]; ts: string };
type Call = {
  id: number; kind: string; direction: string; party_type: string; party_name: string; reason: string; status: string; line: string; title: string;
  agenda?: any[]; policy?: { allowed: boolean; checks: { rule: string; ok: boolean; detail: string }[] }; outcome?: any; summary?: string;
  tokens?: number; created_at: string; started_at?: string; ended_at?: string; duration_s?: number; authorized_by?: string; turns?: Turn[]; scheduled_for?: string;
};
type Sug = { key: string; kind: string; line: string; party_name: string; reason: string; needs_auth: boolean; ref?: any; call_ok?: boolean; block?: string; inbound?: boolean; meta?: any; existing?: any };
type Phase = "idle" | "ringing" | "connecting" | "listening" | "hearing" | "thinking" | "speaking" | "ended";

const STATUS_STYLE: Record<string, string> = {
  scheduled: "bg-tint text-navy", live: "bg-success text-white", ended: "bg-line text-ink", missed: "bg-warn-bg text-warn", blocked: "bg-danger-bg text-danger",
};

function ringtone(ctx: AudioContext) {
  // two short tones, like a phone ringing (no audio file needed)
  const t = ctx.currentTime;
  [0, 0.45].forEach((d) => {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.value = 440; o.connect(g); g.connect(ctx.destination);
    g.gain.setValueAtTime(0.0001, t + d); g.gain.exponentialRampToValueAtTime(0.15, t + d + 0.05); g.gain.exponentialRampToValueAtTime(0.0001, t + d + 0.38);
    o.start(t + d); o.stop(t + d + 0.4);
  });
}

function fmtDur(s: number) { return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`; }

export default function CallsPage() {
  const [data, setData] = useState<any>(null);
  const [tab, setTab] = useState<"merchant" | "customer">("merchant");
  const [sel, setSel] = useState<Call | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [level, setLevel] = useState(0);
  const [typed, setTyped] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [auto, setAuto] = useState(true);
  const [bargeIn, setBargeIn] = useState(false);
  const [approve, setApprove] = useState<Record<string, boolean>>({});
  const [override, setOverride] = useState(true);
  const [ringOn, setRingOn] = useState<"laptop" | "phone">("laptop");
  const [now, setNow] = useState(0);
  const [secure, setSecure] = useState(true);

  const selRef = useRef<Call | null>(null); selRef.current = sel;
  const phaseRef = useRef<Phase>("idle"); phaseRef.current = phase;
  const autoRef = useRef(auto); autoRef.current = auto;
  const bargeRef = useRef(bargeIn); bargeRef.current = bargeIn;
  const audioCtx = useRef<AudioContext | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const analyser = useRef<AnalyserNode | null>(null);
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const player = useRef<HTMLAudioElement | null>(null);
  const ringTimer = useRef<any>(null);
  const vad = useRef({ floor: 0.01, speaking: false, speechMs: 0, silenceMs: 0, startedAt: 0, loud: 0 });
  const transcriptEnd = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    try { setData(await get("/api/calls")); } catch (e: any) { setErr(String(e.message || e).slice(0, 200)); }
  }, []);
  const loadSel = useCallback(async (id?: number) => {
    const cid = id ?? selRef.current?.id; if (!cid) return;
    try { setSel(await get(`/api/calls/${cid}`)); } catch {}
  }, []);
  useEffect(() => { setSecure(window.isSecureContext); setNow(Date.now()); load(); const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, [load]);
  useEffect(() => { transcriptEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [sel?.turns?.length]);
  useEvents((e) => {
    if (e.type === "call_update") { load(); if (e.payload?.call?.id === selRef.current?.id) loadSel(); }
    if (["demo_reset", "connected", "links_sent", "payment_received"].includes(e.type)) load();
  });

  // ---------------- audio: mic + simple energy VAD ----------------
  const ensureMic = async () => {
    if (stream.current) return true;
    if (!secure || !navigator.mediaDevices?.getUserMedia) { setErr("Microphone needs http://localhost:3000/calls (secure context). Use the typed reply box below."); return false; }
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      stream.current = s;
      const ctx = audioCtx.current || new AudioContext(); audioCtx.current = ctx;
      const src = ctx.createMediaStreamSource(s); const an = ctx.createAnalyser(); an.fftSize = 1024; src.connect(an); analyser.current = an;
      // calibrate the room's noise floor for ~0.8 s
      const buf = new Float32Array(an.fftSize); let sum = 0, n = 0; const t0 = performance.now();
      while (performance.now() - t0 < 800) { an.getFloatTimeDomainData(buf); sum += Math.sqrt(buf.reduce((a, x) => a + x * x, 0) / buf.length); n++; await new Promise((r) => setTimeout(r, 40)); }
      vad.current.floor = Math.max(0.004, sum / Math.max(n, 1));
      return true;
    } catch (e: any) { setErr("Microphone blocked: " + e.message + ". Use the typed reply box."); return false; }
  };

  const startRecorder = () => {
    if (!stream.current) return;
    chunks.current = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "audio/webm";
    const r = new MediaRecorder(stream.current, { mimeType: mime });
    r.ondataavailable = (ev) => ev.data.size && chunks.current.push(ev.data);
    r.start(250); rec.current = r;
    Object.assign(vad.current, { speaking: false, speechMs: 0, silenceMs: 0, startedAt: performance.now() });
  };
  const stopRecorder = (): Promise<Blob | null> => new Promise((res) => {
    const r = rec.current; rec.current = null;
    if (!r || r.state === "inactive") return res(null);
    r.onstop = () => res(new Blob(chunks.current, { type: "audio/webm" }));
    r.stop();
  });

  const listen = () => { if (!selRef.current || selRef.current.status === "ended") return; phaseRef.current = "listening"; setPhase("listening"); startRecorder(); };

  // VAD loop
  useEffect(() => {
    const buf = new Float32Array(1024);
    const t = setInterval(async () => {
      const an = analyser.current; if (!an) return;
      an.getFloatTimeDomainData(buf);
      const rms = Math.sqrt(buf.reduce((a, x) => a + x * x, 0) / buf.length);
      setLevel(Math.min(1, rms / (vad.current.floor * 8)));
      const thr = Math.max(vad.current.floor * 3, 0.012), v = vad.current, p = phaseRef.current;
      if (p === "speaking" && bargeRef.current) {               // interrupt Munimji (headphones recommended)
        v.loud = rms > thr * 1.6 ? v.loud + 50 : 0;
        if (v.loud > 300) { player.current?.pause(); v.loud = 0; listen(); }
        return;
      }
      if (!autoRef.current || (p !== "listening" && p !== "hearing")) return;
      if (rms > thr) { v.speechMs += 50; v.silenceMs = 0; if (v.speechMs > 150 && p === "listening") setPhase("hearing"); }
      else if (v.speechMs > 0) v.silenceMs += 50;
      if (v.speechMs >= 350 && v.silenceMs >= 900) { await sendUtterance(); }
      else if (v.speechMs === 0 && performance.now() - v.startedAt > 15000) { await stopRecorder(); startRecorder(); }   // keep blobs small while waiting
    }, 50);
    return () => clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const play = (url?: string | null) => new Promise<void>((res) => {
    if (!url) return res();
    const a = new Audio(abs(url)); player.current = a;
    a.onended = () => res(); a.onerror = () => res(); a.onpause = () => res();
    a.play().catch(() => res());
  });

  const afterReply = async (r: any) => {
    await loadSel(r.call?.id); load();
    if (r.audio_url) { setPhase("speaking"); await play(r.audio_url); }
    if (r.end) { setPhase("ended"); await stopRecorder(); return; }
    if (autoRef.current && stream.current) listen(); else setPhase("listening");
  };

  const sendUtterance = async () => {
    const c = selRef.current; if (!c) return;
    phaseRef.current = "thinking"; setPhase("thinking");
    const blob = await stopRecorder();
    if (!blob || blob.size < 1500) { listen(); return; }
    const fd = new FormData(); fd.append("file", blob, "turn.webm"); fd.append("lang", "hi");
    try {
      const r = await fetch(`${API}/api/calls/${c.id}/turn`, { method: "POST", body: fd });
      if (!r.ok) { const t = await r.text(); if (r.status === 422) { listen(); return; } throw new Error(t); }
      await afterReply(await r.json());
    } catch (e: any) { setErr(String(e.message || e).slice(0, 200)); listen(); }
  };

  const sendTyped = async () => {
    const c = selRef.current; const t = typed.trim(); if (!c || !t) return;
    setTyped(""); await stopRecorder(); setPhase("thinking");
    try { await afterReply(await post(`/api/calls/${c.id}/say`, { text: t })); } catch (e: any) { setErr(String(e.message || e).slice(0, 200)); setPhase("listening"); }
  };
  const simulate = async () => {
    const c = selRef.current; if (!c) return;
    await stopRecorder(); setPhase("thinking");
    try { await afterReply(await post(`/api/calls/${c.id}/simulate`)); } catch (e: any) { setErr(String(e.message || e).slice(0, 200)); setPhase("listening"); }
  };
  const pushToTalk = async (down: boolean) => {
    if (down) { player.current?.pause(); if (!(await ensureMic())) return; setAuto(false); await stopRecorder(); startRecorder(); setPhase("hearing"); }
    else { await sendUtterance(); }
  };

  // ---------------- call lifecycle ----------------
  const ring = (c: Call) => {
    setSel(c); setErr(null); setPhase("ringing");
    const ctx = audioCtx.current || new AudioContext(); audioCtx.current = ctx;
    clearInterval(ringTimer.current); ringtone(ctx); ringTimer.current = setInterval(() => ringtone(ctx), 2200);
  };
  const answer = async () => {
    const c = selRef.current; if (!c) return;
    clearInterval(ringTimer.current); setPhase("connecting");
    const micOk = await ensureMic();
    try {
      const v = await post(`/api/calls/${c.id}/start`); setSel(v); load();
      const first = (v.turns || []).filter((t: Turn) => t.role === "agent").slice(-1)[0];
      setPhase("speaking"); await play(first?.audio_url);
      if (micOk && autoRef.current) listen(); else setPhase("listening");
    } catch (e: any) { setErr(String(e.message || e).slice(0, 300)); setPhase("idle"); }
  };
  const decline = async () => {
    clearInterval(ringTimer.current);
    const c = selRef.current; if (!c) return;
    await post(`/api/calls/${c.id}/decline`).catch(() => {}); setPhase("ended"); loadSel(); load();
  };
  const hangup = async () => {
    player.current?.pause(); await stopRecorder();
    const c = selRef.current; if (!c) return;
    await post(`/api/calls/${c.id}/end?why=hung%20up`).catch(() => {}); setPhase("ended"); loadSel(); load();
  };

  const placeCall = async (s: Sug) => {
    setErr(null);
    try {
      const phone = s.line === "merchant" && ringOn === "phone" && s.kind !== "merchant_inbound";
      const c: Call = await post("/api/calls", { kind: s.kind, party_name: s.party_name, ref: s.ref, approve: !!approve[s.key], override, channel: phone ? "phone" : "laptop" });
      await load();
      if (c.status === "blocked") { setSel(await get(`/api/calls/${c.id}`)); setPhase("idle"); return; }
      if (phone) { setSel(await get(`/api/calls/${c.id}`)); setPhase("idle"); return; }   // it rings in the Munimji app on Rahul's phone; this page mirrors it live
      ring(await get(`/api/calls/${c.id}`));
    } catch (e: any) { setErr(String(e.message || e).slice(0, 300)); }
  };
  const approveCall = async (c: Call) => { const v = await post(`/api/calls/${c.id}/approve`); setSel(v); load(); };

  const calls: Call[] = (data?.calls || []).filter((c: Call) => (tab === "merchant" ? c.line === "merchant" : c.line !== "merchant"));
  const sugs: Sug[] = (data?.suggested || []).filter((s: Sug) => (tab === "merchant" ? s.line === "merchant" : s.line !== "merchant"));
  const outSugs = sugs.filter((s) => !s.inbound), inSugs = sugs.filter((s) => s.inbound);
  const live = sel && sel.status === "live";
  const elapsed = sel?.started_at ? (sel.ended_at ? (new Date(sel.ended_at).getTime() - new Date(sel.started_at).getTime()) / 1000 : Math.max(0, (now - new Date(sel.started_at).getTime()) / 1000)) : 0;
  const incomingToPresenter = sel && sel.direction === "outgoing";   // Munimji is calling the person the presenter plays

  return (
    <main className="min-h-screen bg-bg">
      <header className="flex flex-wrap items-center justify-between gap-3 bg-navy px-5 py-3 text-white">
        <div className="flex items-center gap-3"><Wordmark light size={24} /><div><div className="text-lg font-extrabold">Munimji Calls</div><div className="text-[11px] text-[#bfe9fb]">AI teammate on the phone · every call checked, logged and traceable</div></div></div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded-full bg-white/10 px-3 py-1">Line: <b>{data?.telephony?.active === "twilio" ? "Twilio phone line" : "Laptop (mic + speaker)"}</b>{data?.telephony && !data.telephony.twilio_ready ? " · Twilio-ready" : ""}</span>
          <span className="rounded-full bg-white/10 px-3 py-1">Shop time <b>{data?.shop_time ? new Date(data.shop_time).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }) : "—"}</b></span>
          <span className="rounded-full bg-white/10 px-3 py-1">Groq tokens today <b>{(data?.tokens_today ?? 0).toLocaleString("en-IN")}</b></span>
          <a href="/chats" className="rounded-full bg-white px-3 py-1 font-bold text-navy">💬 WhatsApp</a>
          <a href="/demo" className="rounded-full bg-white/20 px-3 py-1 font-bold">Demo</a>
        </div>
      </header>

      {data && !data.active && <div className="mx-5 mt-3 rounded-xl bg-warn-bg p-3 text-sm text-ink">Rahul has not activated Munimji yet: calls start after activation on the phone.</div>}
      {err && <div className="mx-5 mt-3 flex items-start justify-between gap-3 rounded-xl bg-danger-bg p-3 text-sm text-danger"><span>{err}</span><button onClick={() => setErr(null)} className="font-bold">✕</button></div>}

      <div className="flex gap-2 px-5 pt-4">
        {(["merchant", "customer"] as const).map((t) => (
          <button key={t} onClick={() => setTab(t)} className={`rounded-full px-4 py-2 text-sm font-bold ${tab === t ? "bg-navy text-white" : "bg-surface text-ink shadow-sm"}`}>
            {t === "merchant" ? "📞 Merchant line · Munimji ⇄ Rahul" : "👥 Customers & suppliers"}
          </button>
        ))}
      </div>

      <div className="grid gap-4 p-5 lg:grid-cols-[340px_minmax(0,1fr)_380px]">
        {/* left: what to call + log */}
        <section className="space-y-4">
          <div className="card p-4">
            <div className="text-xs font-bold uppercase tracking-wide text-muted">{tab === "merchant" ? "Munimji would call Rahul about" : "Follow-ups Munimji can make"}</div>
            {tab === "merchant" && (
              <div className="mt-2 flex items-center gap-1 rounded-full bg-bg p-1 text-xs font-bold">
                <span className="px-2 text-muted">Ring on</span>
                {([["laptop", "💻 This laptop"], ["phone", "📱 Rahul's phone (app)"]] as const).map(([k, l]) => (
                  <button key={k} onClick={() => setRingOn(k)} className={`flex-1 rounded-full px-2 py-1 ${ringOn === k ? "bg-navy text-white" : "text-ink"}`}>{l}</button>
                ))}
              </div>
            )}
            {outSugs.length === 0 && <div className="mt-2 text-sm text-muted">{tab === "merchant" ? "—" : "Nothing yet. Send udhaar links first (Bolo: “link bhejo”), or add a wedding order / supplier bill from /demo."}</div>}
            {outSugs.map((s) => (
              <div key={s.key} className="mt-3 rounded-xl border border-line p-3">
                <div className="flex items-center justify-between gap-2"><div className="font-bold text-ink">{s.party_name}</div><span className="rounded-full bg-tint px-2 py-0.5 text-[10px] font-bold text-navy">{s.kind.replace("_", " ")}</span></div>
                <div className="mt-1 text-xs text-muted">{s.reason}</div>
                {s.meta?.promise_date && <div className="mt-1 text-[11px] font-semibold text-success">Promised by {s.meta.promise_date}</div>}
                {s.meta?.dispute && <div className="mt-1 text-[11px] font-semibold text-danger">Disputed: {s.meta.dispute}</div>}
                {s.call_ok === false && <div className="mt-1 text-[11px] font-semibold text-danger">🚫 {s.block}</div>}
                {s.needs_auth && (
                  <label className="mt-2 flex items-center gap-2 text-[11px] text-ink"><input type="checkbox" checked={!!approve[s.key]} onChange={(e) => setApprove({ ...approve, [s.key]: e.target.checked })} />Rahul approves this call (same as his OK in the app)</label>
                )}
                <button onClick={() => placeCall(s)} className="mt-2 w-full rounded-lg bg-blue py-1.5 text-sm font-extrabold text-white">📞 Call now</button>
              </div>
            ))}
            {tab === "customer" && outSugs.some((s) => s.kind === "customer_udhaar") && (
              <label className="mt-3 flex items-center gap-2 text-[11px] text-muted"><input type="checkbox" checked={override} onChange={(e) => setOverride(e.target.checked)} />Demo: skip the 3-day wait after the WhatsApp link (logged on the call)</label>
            )}
          </div>
          {inSugs.length > 0 && (
            <div className="card p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-muted">Incoming: a customer calls the shop&apos;s Munimji number</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {inSugs.map((s) => <button key={s.key} onClick={() => placeCall(s)} className="rounded-full bg-tint px-3 py-1 text-xs font-bold text-navy">↙ {s.party_name}</button>)}
              </div>
            </div>
          )}
          <div className="card p-4">
            <div className="text-xs font-bold uppercase tracking-wide text-muted">Call log ({calls.length})</div>
            {calls.length === 0 && <div className="mt-2 text-sm text-muted">No calls yet.</div>}
            <div className="mt-2 space-y-2">
              {calls.map((c) => (
                <button key={c.id} onClick={() => { setSel(c); loadSel(c.id); if (phase !== "ringing") setPhase(c.status === "live" ? "listening" : "idle"); }}
                  className={`w-full rounded-xl border p-2.5 text-left ${sel?.id === c.id ? "border-blue bg-tint" : "border-line bg-surface"}`}>
                  <div className="flex items-center justify-between gap-2">
                    <div className="truncate text-sm font-bold text-ink">{c.direction === "outgoing" ? "↗" : "↙"} {c.party_name}</div>
                    <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold ${STATUS_STYLE[c.status] || "bg-line"}`}>{c.status}</span>
                  </div>
                  <div className="truncate text-[11px] text-muted">#{c.id} · {c.title}{c.duration_s ? ` · ${fmtDur(c.duration_s)}` : ""}{c.tokens ? ` · ${c.tokens} tok` : ""}</div>
                  {c.summary && <div className="mt-0.5 line-clamp-2 text-[11px] text-ink">{c.summary}</div>}
                </button>
              ))}
            </div>
          </div>
        </section>

        {/* middle: the phone */}
        <section className="card flex min-h-[640px] flex-col overflow-hidden">
          {!sel ? (
            <div className="flex flex-1 flex-col items-center justify-center p-8 text-center text-muted">
              <div className="text-5xl">📞</div>
              <div className="mt-3 text-lg font-bold text-ink">Pick a call on the left</div>
              <div className="mt-1 max-w-md text-sm">Munimji rings; you answer on this laptop and talk as {tab === "merchant" ? "Rahul" : "the customer or supplier"}. Speak naturally in Hindi or Hinglish. Use headphones in a noisy room, or type.</div>
              {!secure && <div className="mt-3 rounded-lg bg-warn-bg p-2 text-xs text-ink">Open <b>http://localhost:3000/calls</b> on the laptop for the microphone.</div>}
            </div>
          ) : (
            <>
              <div className={`px-5 py-4 text-white ${live ? "bg-success" : phase === "ringing" ? "bg-blue" : "bg-device"}`}>
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-[11px] uppercase tracking-wide opacity-80">{phase === "ringing" ? (incomingToPresenter ? `Incoming call to ${sel.party_name}` : `${sel.party_name} is calling Munimji`) : `${sel.direction === "outgoing" ? "Munimji → " + sel.party_name : sel.party_name + " → Munimji"}`}</div>
                    <div className="text-2xl font-black">{phase === "ringing" && incomingToPresenter ? "Munimji · Rahul General Stores" : sel.party_name}</div>
                    <div className="text-xs opacity-90">{sel.title} · {sel.reason}</div>
                  </div>
                  <div className="text-right"><div className="font-mono text-2xl font-bold">{sel.started_at ? fmtDur(elapsed) : "--:--"}</div><div className="text-[11px] opacity-80">#{sel.id} · {sel.status}</div></div>
                </div>
                {phase === "ringing" && (
                  <div className="mt-4 flex gap-3">
                    <button onClick={answer} className="flex-1 rounded-full bg-success py-3 text-lg font-extrabold text-white shadow ring-2 ring-white">✆ Answer</button>
                    {incomingToPresenter && <button onClick={decline} className="flex-1 rounded-full bg-danger py-3 text-lg font-extrabold text-white shadow">✕ Decline</button>}
                  </div>
                )}
                {sel.status === "scheduled" && (sel as any).channel === "phone" && <div className="mt-3 rounded-lg bg-white/15 p-2 text-sm">📱 Ringing Rahul's phone in the Munimji app… the conversation appears here live.</div>}
                {sel.status === "scheduled" && (sel as any).channel !== "phone" && phase !== "ringing" && (
                  <button onClick={() => ring(sel)} className="mt-4 w-full rounded-full bg-white py-2.5 font-extrabold text-navy">📞 Ring now</button>
                )}
                {sel.status === "blocked" && (
                  <div className="mt-3 rounded-lg bg-white/15 p-2 text-sm">🚫 Blocked by policy before dialing: {(sel.policy?.checks || []).filter((x) => !x.ok).map((x) => `${x.rule} (${x.detail})`).join("; ")}
                    {(sel.policy?.checks || []).some((x) => !x.ok && x.rule.startsWith("Rahul approved")) && <button onClick={() => approveCall(sel)} className="ml-2 rounded-full bg-white px-3 py-0.5 text-xs font-bold text-navy">Rahul approves</button>}
                  </div>
                )}
              </div>

              <div className="flex-1 space-y-2 overflow-y-auto bg-bg p-4">
                {(sel.turns || []).map((t) => t.role === "system" ? (
                  <div key={t.id} className="mx-auto max-w-[90%] rounded-lg bg-warn-bg px-3 py-1.5 text-center text-[11px] text-ink">⚙ {t.text}</div>
                ) : (
                  <div key={t.id} className={`flex ${t.role === "agent" ? "justify-start" : "justify-end"}`}>
                    <div className={`max-w-[80%] rounded-2xl px-3.5 py-2 shadow-sm ${t.role === "agent" ? "bg-surface" : "bg-tint"}`}>
                      <div className="text-[10px] font-bold text-muted">{t.role === "agent" ? "🤖 Munimji" : `🧑 ${sel.party_name}`}{t.ms?.input && t.role === "party" ? ` · ${t.ms.input}` : ""}</div>
                      <div className="text-[15px] leading-snug text-ink">{t.text}</div>
                      {t.text_en && t.role === "agent" && <div className="mt-0.5 text-[11px] italic text-muted">{t.text_en}</div>}
                      {(t.actions || []).map((a: any, i: number) => (
                        <div key={i} className={`mt-1 rounded-md px-2 py-1 text-[11px] font-semibold ${a.ok ? "bg-success-bg text-success" : "bg-warn-bg text-ink"}`}>{a.ok ? "✓" : "⏸"} {a.type}{a.note ? `: ${a.note}` : a.error ? `: ${a.error}` : ""}</div>
                      ))}
                      {(t.guard || []).map((g: any, i: number) => <div key={i} className="mt-1 rounded-md bg-danger-bg px-2 py-1 text-[11px] text-danger">🛡 {g.rule} · {g.kind}</div>)}
                    </div>
                  </div>
                ))}
                {phase === "thinking" && <div className="text-xs text-muted">Munimji is thinking…</div>}
                <div ref={transcriptEnd} />
              </div>

              {(live || phase === "listening" || phase === "hearing" || phase === "thinking" || phase === "speaking") && sel.status !== "ended" && (
                <div className="border-t border-line bg-surface p-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 flex-1 items-center gap-2 rounded-full bg-bg px-3">
                      <span className="text-sm">{phase === "speaking" ? "🔊 Munimji speaking" : phase === "thinking" ? "🧠 thinking" : phase === "hearing" ? "🎙 hearing you" : auto ? "🎙 listening" : "🎙 hold to talk"}</span>
                      <div className="h-2 flex-1 overflow-hidden rounded-full bg-line"><div className="h-full bg-success transition-all" style={{ width: `${Math.round((phase === "listening" || phase === "hearing" ? level : 0) * 100)}%` }} /></div>
                    </div>
                    <button onMouseDown={() => pushToTalk(true)} onMouseUp={() => pushToTalk(false)} onTouchStart={() => pushToTalk(true)} onTouchEnd={() => pushToTalk(false)}
                      className="rounded-full bg-navy px-4 py-2 text-sm font-bold text-white">Hold to talk</button>
                    <button onClick={hangup} className="rounded-full bg-danger px-4 py-2 text-sm font-bold text-white">End</button>
                  </div>
                  <div className="mt-2 flex gap-2">
                    <input value={typed} onChange={(e) => setTyped(e.target.value)} onKeyDown={(e) => e.key === "Enter" && sendTyped()} placeholder={`Or type as ${sel.party_name.split(" ")[0]}…`} className="flex-1 rounded-full border border-line px-4 py-2 text-sm outline-none" />
                    <button onClick={sendTyped} className="rounded-full bg-blue px-4 text-sm font-bold text-white">Send</button>
                    <button onClick={simulate} title="Let the AI play the other person for one turn (noisy room / rehearsal)" className="rounded-full bg-tint px-3 text-xs font-bold text-navy">🎭 AI plays {sel.party_name.split(" ")[0]}</button>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-4 text-[11px] text-muted">
                    <label className="flex items-center gap-1"><input type="checkbox" checked={auto} onChange={(e) => { setAuto(e.target.checked); if (e.target.checked && phase === "listening" && !rec.current) listen(); }} />Hands-free (auto-detect when you stop talking)</label>
                    <label className="flex items-center gap-1"><input type="checkbox" checked={bargeIn} onChange={(e) => setBargeIn(e.target.checked)} />Allow interrupting Munimji (use headphones)</label>
                  </div>
                </div>
              )}
              {sel.status === "ended" && sel.summary && <div className="border-t border-line bg-success-bg p-3 text-sm text-ink"><b>Outcome:</b> {sel.summary}</div>}
            </>
          )}
        </section>

        {/* right: agent brain / traceability */}
        <section className="space-y-4">
          <div className="card p-4">
            <div className="text-xs font-bold uppercase tracking-wide text-muted">Agent brain · call #{sel?.id ?? "—"}</div>
            {!sel && <div className="mt-2 text-sm text-muted">Policy checks, agenda, every turn&apos;s model, tokens, timings, actions and guardrails appear here.</div>}
            {sel && (
              <>
                <div className="mt-2 text-[11px] text-muted">Approved by: <b className="text-ink">{sel.authorized_by || (sel.party_type === "merchant" ? "n/a (Rahul's own line)" : "not yet")}</b></div>
                <div className="mt-3 text-xs font-bold text-ink">Policy before dialing</div>
                <div className="mt-1 space-y-1">{(sel.policy?.checks || []).map((x, i) => <div key={i} className="text-[11px]"><span className={x.ok ? "text-success" : "text-danger"}>{x.ok ? "✓" : "✗"}</span> <b>{x.rule}</b> <span className="text-muted">· {x.detail}</span></div>)}</div>
                {(sel.agenda || []).length > 0 && (
                  <>
                    <div className="mt-3 text-xs font-bold text-ink">Agenda (built from live data)</div>
                    <div className="mt-1 space-y-1">{(sel.agenda || []).map((a: any, i: number) => <div key={i} className="text-[11px]"><span className="rounded bg-tint px-1 font-bold text-navy">{a.type}</span> {a.en}</div>)}</div>
                  </>
                )}
                <div className="mt-3 text-xs font-bold text-ink">Turns</div>
                <div className="mt-1 space-y-1.5">
                  {(sel.turns || []).filter((t) => t.role === "agent" && t.ms?.model).map((t) => (
                    <div key={t.id} className="rounded-lg bg-bg p-2 text-[11px]">
                      <div className="font-semibold text-ink">{t.ms.model?.split("/").pop()} · {t.tokens} tok · LLM {t.ms.llm_ms} ms{t.ms.stt_ms ? ` · STT ${t.ms.stt_ms} ms` : ""}</div>
                      {(t.actions || []).map((a: any, i: number) => <div key={i} className={a.ok ? "text-success" : "text-warn"}>→ {a.type} {a.ok ? "✓" : `⏸ ${a.error || ""}`}</div>)}
                      {(t.guard || []).map((g: any, i: number) => <div key={i} className="text-danger">🛡 {g.rule}: {g.kind}{g.amounts ? ` ${g.amounts.map((x: number) => inr(x)).join(", ")}` : ""}</div>)}
                    </div>
                  ))}
                </div>
                <div className="mt-3 text-[11px] text-muted">Tokens this call: <b className="text-ink">{sel.tokens || 0}</b></div>
              </>
            )}
          </div>
          <div className="card p-4 text-[11px] leading-relaxed text-muted">
            <div className="text-xs font-bold text-ink">What Munimji can never do on a call</div>
            Threaten, shame or mention police, courts or CIBIL · ask for OTP/PIN/card · add interest or waive dues · pretend to be human · call family Rahul blocked · call outside 8 am–7 pm · call before the WhatsApp link had 3 days · send a link nobody agreed to · move money (payments and loans need Rahul&apos;s tap in the app).
            <div className="mt-2">Every amount spoken is checked against the shop&apos;s data (R8); unsafe sentences are replaced before they are spoken.</div>
          </div>
        </section>
      </div>
    </main>
  );
}
