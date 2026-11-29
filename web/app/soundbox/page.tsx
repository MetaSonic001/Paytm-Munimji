"use client";
import QRCode from "qrcode";
import { useEffect, useRef, useState } from "react";
import { abs, API, get, inr, post, useEvents, webUrl, Wordmark } from "@/lib/api";

type Line = { text: string; who: "soundbox" | "munimji"; at: string };

export default function Soundbox() {
  const [on, setOn] = useState(false);
  const [lcd, setLcd] = useState<{ top: string; main: string }>({ top: "READY", main: "₹ 0" });
  const [speaking, setSpeaking] = useState(false);
  const [lines, setLines] = useState<Line[]>([]);
  const [count, setCount] = useState(0);
  const [gap, setGap] = useState<{ before: number; after: number; weekday: string } | null>(null);
  const [priv, setPriv] = useState<any>(null);
  const [qr, setQr] = useState<{ url: string; img: string; customer: string; amount: number } | null>(null);
  const [shopQr, setShopQr] = useState<{ url: string; img: string } | null>(null);
  const [hf, setHf] = useState<"off" | "listening" | "hearing" | "thinking" | "awake" | "speaking">("off");
  const [heard, setHeard] = useState<string>("");
  const [lat, setLat] = useState<number | null>(null);
  const hfRef = useRef(hf);
  hfRef.current = hf;
  const awakeUntil = useRef(0);
  const queue = useRef<string[]>([]);
  const playing = useRef(false);
  const audio = useRef<HTMLAudioElement | null>(null);

  const say = (who: Line["who"], text: string) =>
    setLines((l) => [{ who, text, at: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }) }, ...l].slice(0, 6));

  const pump = () => {
    if (playing.current || !queue.current.length || !audio.current) return;
    playing.current = true; setSpeaking(true);
    audio.current.src = abs(queue.current.shift()!);
    audio.current.play().catch(() => { playing.current = false; setSpeaking(false); });
  };
  const enqueue = (urls: string[]) => { queue.current.push(...urls); pump(); };

  useEffect(() => {
    audio.current = new Audio();
    audio.current.onended = () => {
      playing.current = false; setSpeaking(false);
      if (!queue.current.length && hfRef.current === "speaking") setHf(Date.now() < awakeUntil.current ? "awake" : "listening");
      setTimeout(pump, 250);
    };
  }, []);

  const loadQr = async () => {
    try {
      const ev = await get("/api/console/trace?limit=80");
      const sent = ev.events.find((e: any) => e.type === "links_sent")?.payload?.sent ?? [];
      const paid = new Set(ev.events.filter((e: any) => e.type === "payment_received").map((e: any) => e.payload.link_id));
      const next = sent.find((s: any) => !paid.has(s.link_id));
      if (next) setQr({ url: webUrl(next.url), img: await QRCode.toDataURL(webUrl(next.url), { margin: 1, width: 360 }), customer: next.customer, amount: next.amount });
      else setQr(null);
    } catch {}
  };
  const loadPriv = () => get("/api/prefs").then(setPriv).catch(() => {});
  // the shop's own Paytm QR (any UPI app can pay it) + today's real transaction count from the live ledger
  const loadShop = async () => {
    try {
      const s = await get("/api/live/shop");
      setShopQr({ url: webUrl(s.qr_url), img: await QRCode.toDataURL(webUrl(s.qr_url), { margin: 1, width: 360 }) });
      const t = await get("/api/live/today");
      setCount(t.txns.filter((x: any) => x.channel === "paytm" && x.direction === "in").length);
    } catch {}
  };
  useEffect(() => { loadQr(); loadPriv(); loadShop(); }, []);

  useEvents((e) => {
    if (e.type === "connected") { loadQr(); loadPriv(); loadShop(); }   // also after a backend restart
    if (e.type === "prefs_updated" || e.type === "activated" || e.type === "demo_reset") loadPriv();
    if (e.type === "soundbox") {
      const p = e.payload;
      if (p.kind === "payment") {
        setLcd({ top: "PAYMENT RECEIVED", main: inr(p.amount).replace("₹", "₹ ") });
        setCount((c) => c + 1);
        say("soundbox", p.text);
        if (p.munimji_text) say("munimji", p.munimji_text);
        if (p.weekday) setGap({ before: p.gap_before, after: p.gap_after, weekday: p.weekday });
        if (on && p.audio?.length) enqueue(p.audio);
      } else if (p.text) {
        say("munimji", p.text);
        if (on) get(`/api/tts?text=${encodeURIComponent(p.text)}&lang=hi`).then((r) => enqueue([r.audio_url])).catch(() => {});
      }
      loadQr();
    } else if (e.type === "links_sent") {
      loadQr();
      say("munimji", `उधार के ${e.payload.sent.length} पेमेंट लिंक भेजे गए।`);
    } else if (e.type === "demo_reset") {
      setLines([]); setLcd({ top: "READY", main: "₹ 0" }); setQr(null); setGap(null); loadShop();
    }
  });


  // ---------- Hands-free "Suno Munimji" (browser VAD -> Whisper -> deterministic brain) ----------
  const startHandsFree = async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    const ctx = new AudioContext();
    const src = ctx.createMediaStreamSource(stream);
    const an = ctx.createAnalyser(); an.fftSize = 1024; src.connect(an);
    const buf = new Float32Array(an.fftSize);
    let floor = 0.01, rec: MediaRecorder | null = null, chunks: Blob[] = [], started = 0, lastVoice = 0;
    setHf("listening");
    const tick = () => {
      an.getFloatTimeDomainData(buf);
      let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
      const rms = Math.sqrt(s / buf.length);
      const busy = hfRef.current === "thinking" || hfRef.current === "speaking" || playing.current;
      if (!rec) floor = floor * 0.98 + rms * 0.02;
      const thr = Math.max(0.018, floor * 3);
      const now = performance.now();
      if (!busy && rms > thr) {
        lastVoice = now;
        if (!rec) {
          chunks = []; started = now;
          rec = new MediaRecorder(stream, { mimeType: MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "" });
          rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
          rec.onstop = () => {
            const dur = performance.now() - started;
            const blob = new Blob(chunks, { type: "audio/webm" });
            if (dur > 450) send(blob); else setHf(Date.now() < awakeUntil.current ? "awake" : "listening");
          };
          rec.start(100);
          setHf((h) => (h === "awake" ? "awake" : "hearing"));
        }
      }
      if (rec && (now - lastVoice > 750 || now - started > 9000)) { rec.stop(); rec = null; }
      requestAnimationFrame(tick);
    };
    tick();
  };
  const send = async (blob: Blob) => {
    setHf("thinking");
    const fd = new FormData(); fd.append("file", blob, "seg.webm"); fd.append("device", "soundbox"); fd.append("lang", "hi");
    try {
      const r = await (await fetch(API + "/api/voice/wake", { method: "POST", body: fd })).json();
      if (r.ignored) { setHeard(r.transcript ? `(ignored) ${r.transcript}` : ""); setHf(Date.now() < awakeUntil.current ? "awake" : "listening"); return; }
      awakeUntil.current = Date.now() + 12000;
      setHeard(r.transcript); setLat(r.timings?.total_ms ?? null);
      setLcd({ top: "MUNIMJI", main: r.intent === "greet" ? "जी, बोलिए?" : "🧮" });
      say("munimji", r.reply);
      setHf("speaking");
      enqueue([r.audio_url]);
    } catch { setHf("listening"); }
  };
  const briefing = async () => {
    setLcd({ top: "MUNIMJI", main: "सुबह की बात" });
    const b = await get("/api/briefing?lang=hi&device=soundbox");
    say("munimji", b.text);
    if (b.audio_url) enqueue([b.audio_url]);
  };
  const power = async () => {
    setOn(true);
    try { const a = new Audio(); a.muted = true; await a.play().catch(() => {}); } catch {}
    const r = await get(`/api/tts?text=${encodeURIComponent("पेटीएम साउंडबॉक्स चालू है। मुनीमजी आपके साथ है।")}&lang=hi&voice_name=hi-IN-MadhurNeural`);
    enqueue([r.audio_url]);
  };

  return (
    <main className="min-h-screen bg-[radial-gradient(ellipse_at_top,#1b2f52,#070b12_70%)] p-4 text-white sm:p-8">
      <div className="mx-auto flex max-w-6xl flex-col items-center gap-8 lg:flex-row lg:items-start lg:justify-center">
        {/* Device */}
        <div className="flex flex-col items-center">
          <div className={`relative w-[300px] rounded-[44px] bg-gradient-to-b from-[#1d2738] to-[#0a0f18] p-5 shadow-[0_30px_80px_rgba(0,0,0,0.6),inset_0_2px_0_rgba(255,255,255,0.08)] sm:w-[340px] ${speaking ? "speaking" : ""}`}>
            {/* top display */}
            <div className="lcd rounded-2xl px-4 py-3 text-center">
              <div className="text-[11px] tracking-[0.2em] opacity-80">{lcd.top}</div>
              <div className="pop mt-1 text-4xl font-bold" key={lcd.main}>{lcd.main}</div>
              <div className="mt-1 flex justify-between text-[10px] opacity-70"><span>4G ▮▮▮▯</span><span>TXN TODAY {count}</span><span>🔋 92%</span></div>
            </div>
            {/* grille */}
            <div className="grille mx-auto mt-5 h-[220px] w-[220px] rounded-full shadow-[inset_0_8px_24px_rgba(0,0,0,0.8)] sm:h-[250px] sm:w-[250px]" />
            <div className="mt-4 flex items-center justify-between px-2">
              <Wordmark light size={30} />
              <div className={`h-3 w-3 rounded-full ${on ? (speaking ? "bg-blue" : "bg-[#3ddc84]") : "bg-[#5a6270]"}`} />
            </div>
            <div className="mt-1 px-2 text-[11px] tracking-wide text-[#8fa3bf]">SOUNDBOX · with Munimji AI</div>
            {/* buttons */}
            <div className="mt-4 flex justify-center gap-3">
              <button onClick={briefing} disabled={!on} className="rounded-full bg-blue px-4 py-2 text-sm font-bold text-white disabled:opacity-40">🎙 Munimji</button>
            </div>
          </div>
          {priv ? (
            <div className={`mt-4 flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-semibold ${!priv.soundbox_on ? "bg-white/10 text-[#8fa3bf]" : priv.talking_now ? "bg-[#3ddc84]/15 text-[#3ddc84]" : "bg-[#f5a524]/15 text-[#f5c46b]"}`}>
              <span>{!priv.soundbox_on ? "🔕" : priv.talking_now ? "🔊" : "🔒"}</span>
              {!priv.soundbox_on ? "Munimji: app only" : priv.talking_now ? "Munimji time: may speak money details" : `Private: money talk only ${priv.soundbox.talk_times.map((t: string[]) => t.join("–")).join(", ") || "on the phone"}`}
            </div>
          ) : null}
          {on && <button onClick={() => post("/api/soundbox/test?amount=100")} className="mt-3 text-xs text-[#8fa3bf] underline-offset-2 hover:underline">Simulate a ₹100 walk-in payment</button>}
          {!on && (
            <button onClick={power} className="mt-6 rounded-full bg-blue px-8 py-3 text-lg font-extrabold shadow-lg">⏻ Power on (enable sound)</button>
          )}
          {on && hf === "off" && (
            <button onClick={startHandsFree} className="mt-6 rounded-full bg-white px-6 py-3 text-base font-extrabold text-navy shadow-lg">🎙 Enable hands-free · “Suno Munimji”</button>
          )}
          {hf !== "off" && (
            <div className="mt-6 flex flex-col items-center">
              <div className={`flex items-center gap-2 rounded-full px-5 py-2 text-sm font-bold ${hf === "awake" ? "bg-blue text-white speaking" : hf === "thinking" ? "bg-[#f5a524] text-black" : hf === "speaking" ? "bg-[#3ddc84] text-black" : "bg-white/10"}`}>
                <span className={`h-2.5 w-2.5 rounded-full ${hf === "hearing" ? "animate-ping bg-white" : "bg-current"}`} />
                {hf === "listening" && "Listening for “Suno Munimji” / “Hey Munimji”"}
                {hf === "hearing" && "Hearing…"}
                {hf === "thinking" && "Munimji soch rahe hain…"}
                {hf === "awake" && "जी, बोलिए… (awake)"}
                {hf === "speaking" && "Munimji bol rahe hain"}
              </div>
              {heard && <div className="mt-2 max-w-xs text-center text-xs text-[#8fa3bf]">heard: “{heard}”{lat ? ` · ${lat} ms` : ""}</div>}
            </div>
          )}
        </div>

        {/* QR standee + live captions */}
        <div className="flex w-full max-w-md flex-col gap-4">
          <div className="rounded-3xl bg-white p-5 text-ink shadow-2xl">
            <div className="flex items-center justify-between"><Wordmark size={26} /><span className="text-xs font-bold text-muted">Accepted here · UPI</span></div>
            <div className="mt-1 font-extrabold">Rahul General Stores</div>
            <div className="text-xs text-muted">Borivali West, Mumbai</div>
            {shopQr && (
              <div className="mt-3 flex items-center gap-4">
                <img src={shopQr.img} alt="Shop QR: scan and pay any amount" className="h-40 w-40 rounded-lg border border-line" />
                <div>
                  <div className="text-xs font-bold text-blue">SCAN &amp; PAY</div>
                  <div className="text-lg font-black">Any amount, any UPI app</div>
                  <div className="mt-1 text-xs text-muted">Scan with your phone camera. Sandbox: no money moves. The Soundbox announces it and Rahul&apos;s app updates live.</div>
                </div>
              </div>
            )}
            {qr ? (
              <div className="mt-4 flex items-center gap-4 border-t border-line pt-4">
                <img src={qr.img} alt="pay link QR" className="h-40 w-40 rounded-lg border border-line" />
                <div>
                  <div className="text-xs font-bold text-blue">PAYMENT REQUEST</div>
                  <div className="text-lg font-black">{qr.customer}</div>
                  <div className="text-2xl font-black text-navy">{inr(qr.amount)}</div>
                  <div className="mt-1 text-xs text-muted">Scan with your phone camera to clear this due.</div>
                </div>
              </div>
            ) : (
              <div className="mt-3 rounded-xl bg-tint p-3 text-xs text-navy">No pending udhaar requests. When Rahul sends payment links, the next one shows here too.</div>
            )}
          </div>
          {gap && (
            <div key={gap.after} className="pop rounded-3xl bg-white p-5 text-ink shadow-2xl">
              <div className="text-xs font-bold text-muted">{gap.weekday.toUpperCase()}&apos;S CASH GAP · UPDATED JUST NOW</div>
              <div className="mt-1 flex items-baseline gap-3">
                <span className="text-2xl font-bold text-muted line-through">{inr(gap.before)}</span>
                <span className="text-2xl">→</span>
                <span className={`text-4xl font-black ${gap.after > 0 ? "text-danger" : "text-success"}`}>{gap.after > 0 ? inr(gap.after) : "SAFE ✓"}</span>
              </div>
              <div className="mt-1 text-xs text-muted">Payment confirmed, ledger updated and forecast recalculated.</div>
            </div>
          )}
          <div className="rounded-3xl bg-white/5 p-5 ring-1 ring-white/10">
            <div className="text-xs font-bold tracking-widest text-[#8fa3bf]">ANNOUNCEMENTS</div>
            {lines.length === 0 && <div className="mt-3 text-sm text-[#8fa3bf]">Payments and Munimji&apos;s replies appear here as the Soundbox speaks them.</div>}
            {lines.map((l, i) => (
              <div key={i} className={`mt-3 ${i === 0 ? "pop" : "opacity-70"}`}>
                <div className="text-[11px] text-[#8fa3bf]">{l.at} · {l.who === "soundbox" ? "🔊 Soundbox" : "🧮 Munimji"}</div>
                <div className={`text-lg leading-snug ${l.who === "munimji" ? "text-[#bfe9fb]" : "text-white"}`}>{l.text}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}
