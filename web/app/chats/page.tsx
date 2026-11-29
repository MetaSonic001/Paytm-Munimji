"use client";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { get, inr, post, useEvents, Wordmark } from "@/lib/api";

// Simulated WhatsApp Business for Rahul's shop (sandbox, no real messages). Everything Munimji sends to customers lands
// here live; production uses the WhatsApp Business Cloud API with the same messages and sent/delivered/read ticks.
// Desktop: two panes like WhatsApp Web. Phone: one pane at a time with a back arrow, like the app.

type Msg = {
  id: number; chat_id: string; direction: "in" | "out" | "system"; author: string; text: string; kind: string;
  link_id?: string | null; amount?: number | null; status: string; ts: string; meta?: any; link_status?: string | null;
};
type Chat = { id: string; name: string; kind: string; phone?: string; unread: number; last_ts?: string; last?: Msg; about?: string; area?: string };

const KIND_COLOR: Record<string, string> = { customer: "#25a3d8", supplier: "#e08a1e", family: "#9b59b6", group: "#5a8f29", staff: "#7f8c8d", landlord: "#c0392b", buyer: "#d35400" };
const FILTERS = [["all", "All"], ["unread", "Unread"], ["customer", "Customers"], ["supplier", "Suppliers"], ["group", "Groups"]] as const;

// our own doodle pattern (not WhatsApp's artwork): faint shop icons on the chat wallpaper
const DOODLE = `url("data:image/svg+xml;utf8,${encodeURIComponent(
  `<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160' fill='none' stroke='#d6cfc4' stroke-width='1.3' opacity='.55'>
  <circle cx='20' cy='22' r='7'/><path d='M60 14h18v14H60zM64 14v-4h10v4'/><path d='M112 20l8 8 14-16'/><path d='M18 72c6-8 16-8 22 0'/>
  <rect x='70' y='60' width='22' height='16' rx='3'/><path d='M74 66h14M74 71h9'/><circle cx='130' cy='70' r='9'/><path d='M126 70h8M130 66v8'/>
  <path d='M14 120l10-10 10 10-10 10z'/><path d='M60 112c0 8 18 8 18 0s-18-8-18 0'/><path d='M108 118h22l-4 14h-14z'/><circle cx='114' cy='136' r='2'/><circle cx='124' cy='136' r='2'/></svg>`
)}")`;

function initials(n: string) { return n.replace(/[^A-Za-z ]/g, "").split(" ").filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase() || "•"; }
function hhmm(ts?: string) { return ts ? new Date(ts).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", hour12: true }).toLowerCase() : ""; }
function dayDiff(ts: string, now?: string) {
  const d = new Date(ts), n = now ? new Date(now) : new Date();
  return Math.round((new Date(n.toDateString()).getTime() - new Date(d.toDateString()).getTime()) / 86400000);
}
function dayLabel(ts?: string, now?: string) {
  if (!ts) return "";
  const diff = dayDiff(ts, now);
  return diff === 0 ? "Today" : diff === 1 ? "Yesterday" : diff < 7 ? new Date(ts).toLocaleDateString("en-IN", { weekday: "long" }) : new Date(ts).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}
function listTime(ts?: string, now?: string) {
  if (!ts) return "";
  const diff = dayDiff(ts, now);
  return diff === 0 ? hhmm(ts) : diff === 1 ? "Yesterday" : diff < 7 ? new Date(ts).toLocaleDateString("en-IN", { weekday: "short" }) : new Date(ts).toLocaleDateString("en-IN", { day: "2-digit", month: "2-digit", year: "2-digit" });
}

function Ticks({ s, size = 16 }: { s: string; size?: number }) {
  const color = s === "read" ? "var(--wa-tick)" : "var(--wa-meta)";
  if (s === "sent") return <svg width={size} height={size * 0.7} viewBox="0 0 16 11" className="inline-block shrink-0"><path d="M4 6l3 3 6-7" stroke={color} strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>;
  return (
    <svg width={size + 2} height={size * 0.7} viewBox="0 0 18 11" className="inline-block shrink-0">
      <path d="M1 6l3 3 6-7" stroke={color} strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M7 8l1 1 6-7" stroke={color} strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Icon({ d, className = "" }: { d: string; className?: string }) {
  return <svg viewBox="0 0 24 24" width="22" height="22" className={className} fill="currentColor"><path d={d} /></svg>;
}
const I = {
  back: "M12 4l1.4 1.4L7.8 11H20v2H7.8l5.6 5.6L12 20l-8-8z",
  search: "M15.5 14h-.8l-.3-.3A6.5 6.5 0 1 0 9.5 16a6.5 6.5 0 0 0 4.2-1.6l.3.3v.8l5 5 1.5-1.5-5-5zm-6 0a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9z",
  dots: "M12 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4zm0 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4z",
  phone: "M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.6.1.3 0 .7-.2 1z",
  video: "M17 10.5V7a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3.5l4 4v-11z",
  emoji: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 18a8 8 0 1 1 0-16 8 8 0 0 1 0 16zm-3.5-9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zm7 0a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM12 17.5c2.3 0 4.3-1.4 5.1-3.5H6.9c.8 2.1 2.8 3.5 5.1 3.5z",
  clip: "M16.5 6v11.5a4 4 0 0 1-8 0V5a2.5 2.5 0 0 1 5 0v10.5a1 1 0 0 1-2 0V6H10v9.5a2.5 2.5 0 0 0 5 0V5a4 4 0 0 0-8 0v12.5a5.5 5.5 0 0 0 11 0V6h-1.5z",
  send: "M2 21l21-9L2 3v7l15 2-15 2z",
  mic: "M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.9V21h2v-3.1a7 7 0 0 0 6-6.9h-2z",
  chats: "M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2z",
  status: "M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2zm0 18a8 8 0 1 1 8-8 8 8 0 0 1-8 8zm0-13a5 5 0 1 0 5 5 5 5 0 0 0-5-5z",
  lock: "M12 17a2 2 0 1 0 0-4 2 2 0 0 0 0 4zm6-9h-1V6a5 5 0 0 0-10 0v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2zM9 6a3 3 0 0 1 6 0v2H9z",
  plus: "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z",
};

function Avatar({ c, size = 49 }: { c: Chat; size?: number }) {
  return (
    <div className="flex shrink-0 items-center justify-center rounded-full font-semibold text-white" style={{ width: size, height: size, background: KIND_COLOR[c.kind] || "#7f8c8d", fontSize: size / 2.7 }}>
      {c.kind === "group" ? "👥" : initials(c.name)}
    </div>
  );
}

function LinkCard({ m, chatId, keep }: { m: Msg; chatId: string; keep: string }) {
  const paid = m.meta?.paid || m.link_status === "paid";
  const cancelled = m.link_status === "cancelled";
  const advance = m.meta?.purpose === "advance";
  return (
    <div className="mb-1 mt-1 overflow-hidden rounded-md bg-black/[.04]">
      <div className="flex items-center justify-between bg-navy px-3 py-2"><Wordmark light size={15} /><span className="text-[10px] font-semibold text-tint">UPI payment request</span></div>
      <div className="bg-surface px-3 py-2">
        <div className="text-[11px] text-[var(--wa-meta)]">{advance ? "Advance · wedding order" : "Udhaar"} · Rahul General Stores</div>
        <div className="text-[22px] font-bold leading-tight text-ink">{inr(m.amount ?? 0)}</div>
      </div>
      {paid ? <div className="border-t border-[var(--wa-line)] bg-surface py-2 text-center text-[13px] font-semibold text-success">✓ Paid</div>
        : cancelled ? <div className="border-t border-[var(--wa-line)] bg-surface py-2 text-center text-[13px] text-[var(--wa-meta)]">Replaced by a newer link</div>
        : <a href={`/pay/${m.link_id}?back=${encodeURIComponent(`/chats?c=${chatId}`)}${keep ? "&" + keep : ""}`} className="block border-t border-[var(--wa-line)] bg-surface py-2 text-center text-[14px] font-semibold text-wa-tick hover:bg-[var(--wa-hover)]">Pay with Paytm</a>}
    </div>
  );
}

function Bubble({ m, chatId, keep, first }: { m: Msg; chatId: string; keep: string; first: boolean }) {
  if (m.direction === "system") {
    const call = m.kind === "call", pay = m.kind === "payment";
    return (
      <div className="my-1.5 flex justify-center px-2">
        <div className={`max-w-[92%] rounded-lg px-3 py-1.5 text-center text-[12.5px] shadow-[0_1px_.5px_rgba(11,20,26,.13)] ${pay ? "bg-success-bg text-success" : call ? "bg-surface text-ink" : "bg-wa-pill text-ink"}`}>
          {pay ? "✅ " : call ? "" : ""}{m.text}<span className="ml-2 align-bottom text-[11px] text-[var(--wa-meta)]">{hhmm(m.ts)}</span>
        </div>
      </div>
    );
  }
  const out = m.direction === "out";
  const byMunimji = out && m.author === "Munimji";
  const text = m.kind === "link" ? m.text.replace(/https?:\/\/\S+/, "").replace(/:\s*—/, " —").replace(/:\s*$/, "") : m.text;
  return (
    <div className={`flex ${out ? "justify-end" : "justify-start"} ${first ? "mt-2" : "mt-[2px]"} px-[4%] md:px-[7%]`}>
      <div className={`relative max-w-[85%] rounded-lg px-[7px] pb-[6px] pt-[6px] text-[14.2px] leading-[19px] text-ink shadow-[0_1px_.5px_rgba(11,20,26,.13)] md:max-w-[65%] ${out ? "bg-wa-out" : "bg-surface"} ${first ? (out ? "rounded-tr-none" : "rounded-tl-none") : ""} ${m.kind === "link" ? "w-[270px]" : ""}`}>
        {first && (
          <svg viewBox="0 0 8 13" width="8" height="13" className={`absolute top-0 ${out ? "-right-2" : "-left-2 -scale-x-100"}`}>
            <path d="M0 0h8L0 13z" fill={out ? "var(--wa-out)" : "var(--surface)"} />
          </svg>
        )}
        {byMunimji && <div className="mb-0.5 text-[12px] font-semibold text-wa-head">🤖 Munimji (AI) · for Rahul</div>}
        {m.kind === "link" && <LinkCard m={m} chatId={chatId} keep={keep} />}
        <span className="whitespace-pre-wrap break-words">{text}</span>
        <span className="float-right ml-2 mt-[6px] inline-flex translate-y-[3px] items-center gap-[3px] text-[11px] leading-none text-[var(--wa-meta)]">
          {hhmm(m.ts)}{out && <Ticks s={m.status} />}
        </span>
      </div>
    </div>
  );
}

function ChatsInner() {
  const sp = useSearchParams();
  const router = useRouter();
  const [chats, setChats] = useState<Chat[]>([]);
  const [now, setNow] = useState<string>();
  const [open, setOpen] = useState<string | null>(sp.get("c"));
  const [conv, setConv] = useState<any>(null);
  const [text, setText] = useState("");
  const [as, setAs] = useState<"customer" | "rahul">("customer");
  const [q, setQ] = useState("");
  const [filter, setFilter] = useState<string>("all");
  const [flash, setFlash] = useState<Record<string, number>>({});
  const [typing, setTyping] = useState<Record<string, boolean>>({});
  const scroll = useRef<HTMLDivElement>(null);
  const keep = sp.get("apiport") ? `apiport=${sp.get("apiport")}` : "";

  const loadList = useCallback(async () => {
    try { const d = await get("/api/wa/chats"); setChats(d.chats); setNow(d.now); } catch {}
  }, []);
  const loadChat = useCallback(async (id: string | null) => {
    if (!id) { setConv(null); return; }
    try { const d = await get(`/api/wa/chats/${id}`); setConv(d); post(`/api/wa/chats/${id}/read`).catch(() => {}); } catch { setConv(null); }
  }, []);

  useEffect(() => { loadList(); }, [loadList]);
  useEffect(() => { loadChat(open); }, [open, loadChat]);
  useEffect(() => { setTimeout(() => scroll.current?.scrollTo({ top: 1e9, behavior: "smooth" }), 60); }, [conv?.messages?.length, open]);

  const openRef = useRef(open); openRef.current = open;
  useEvents((e) => {
    if (e.type === "wa_message") {
      const cid = e.payload.chat_id;
      if (e.payload.message?.direction === "in") {      // show "typing…" briefly, like the real app
        setTyping((t) => ({ ...t, [cid]: true })); setTimeout(() => setTyping((t) => ({ ...t, [cid]: false })), 1200);
      }
      setFlash((f) => ({ ...f, [cid]: Date.now() }));
      loadList();
      if (cid === openRef.current) loadChat(cid);
    } else if (e.type === "wa_status" || e.type === "wa_link_paid") {
      if (e.payload.chat_id === openRef.current) loadChat(openRef.current);
      loadList();
    } else if (["demo_reset", "connected"].includes(e.type)) { loadList(); loadChat(openRef.current); }
  });

  const pick = (id: string | null) => { setOpen(id); router.replace(id ? `/chats?c=${id}${keep ? "&" + keep : ""}` : `/chats${keep ? "?" + keep : ""}`); };
  const send = async () => {
    const t = text.trim(); if (!t || !open) return;
    setText("");
    try { await post(`/api/wa/chats/${open}/${as === "customer" ? "reply" : "send"}`, { text: t }); } catch {}
    loadChat(open);
  };

  const chat: Chat | undefined = chats.find((c) => c.id === open) || conv?.chat;
  const shown = chats.filter((c) => (!q || c.name.toLowerCase().includes(q.toLowerCase()))
    && (filter === "all" || (filter === "unread" ? c.unread > 0 : filter === "group" ? c.kind === "group" : c.kind === filter)));
  const msgs: Msg[] = conv?.messages || [];
  const sub = chat ? (typing[chat.id] ? "typing…" : chat.kind === "group" ? "tap here for group info" : conv?.profile?.relation || chat.phone || "") : "";

  return (
    <main className="flex h-[100dvh] w-full overflow-hidden bg-[var(--wa-panel)] md:items-stretch md:bg-[#d1d7db]">
      <div className="relative mx-auto flex h-full w-full max-w-[1600px] overflow-hidden bg-surface md:my-[19px] md:h-[calc(100dvh-38px)] md:w-[calc(100%-38px)] md:shadow-[0_6px_18px_rgba(11,20,26,.05)]">
        {/* desktop icon rail */}
        <nav className="hidden w-16 shrink-0 flex-col items-center gap-3 border-r border-[var(--wa-line)] bg-[var(--wa-panel)] py-4 text-[var(--wa-meta)] md:flex">
          <div className="rounded-full bg-black/5 p-2 text-ink"><Icon d={I.chats} /></div>
          <Icon d={I.status} />
          <a href="/calls" title="Munimji calls" className="hover:text-ink"><Icon d={I.phone} /></a>
          <div className="mt-auto flex h-9 w-9 items-center justify-center rounded-full bg-navy text-[11px] font-bold text-white">RG</div>
        </nav>

        {/* chat list */}
        <section className={`${open ? "hidden md:flex" : "flex"} w-full min-w-0 flex-col border-r border-[var(--wa-line)] bg-surface md:w-[30%] md:min-w-[340px] md:max-w-[480px]`}>
          {/* phone header (app style) */}
          <div className="bg-wa-head px-4 pb-0 pt-3 text-white md:hidden">
            <div className="flex items-center justify-between">
              <div className="text-[21px] font-semibold">Rahul General Stores</div>
              <div className="flex items-center gap-4"><a href="/calls"><Icon d={I.phone} /></a><Icon d={I.search} /><Icon d={I.dots} /></div>
            </div>
            <div className="mt-1 text-[11px] opacity-80">WhatsApp Business · simulated for the Munimji demo</div>
            <div className="mt-2 flex text-[14px] font-semibold uppercase tracking-wide">
              <div className="flex-1 border-b-[3px] border-white pb-2 text-center">Chats</div>
              <div className="flex-1 pb-2 text-center opacity-70">Updates</div>
              <a href="/calls" className="flex-1 pb-2 text-center opacity-70">Calls</a>
            </div>
          </div>
          {/* desktop header (web style) */}
          <div className="hidden items-center justify-between px-4 pb-2 pt-4 md:flex">
            <div><div className="text-[22px] font-bold text-ink">Chats</div><div className="text-[11px] text-[var(--wa-meta)]">Rahul General Stores · Business · simulated</div></div>
            <div className="flex items-center gap-4 text-[var(--wa-meta)]"><Icon d={I.plus} /><Icon d={I.dots} /></div>
          </div>
          <div className="px-3 pb-2 pt-2 md:pt-0">
            <div className="flex items-center gap-3 rounded-lg bg-[var(--wa-panel)] px-3 py-[7px] text-[var(--wa-meta)]">
              <Icon d={I.search} className="h-[18px] w-[18px]" />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search" className="w-full bg-transparent text-[14px] text-ink outline-none placeholder:text-[var(--wa-meta)]" />
            </div>
            <div className="mt-2 flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none]">
              {FILTERS.map(([k, l]) => (
                <button key={k} onClick={() => setFilter(k)} className={`shrink-0 rounded-full px-3 py-[5px] text-[13.5px] ${filter === k ? "bg-success-bg font-semibold text-[var(--wa-dark)]" : "bg-[var(--wa-panel)] text-[var(--wa-meta)]"}`}>{l}</button>
              ))}
            </div>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto">
            {shown.map((c) => {
              const fresh = flash[c.id] && Date.now() - flash[c.id] < 4000;
              const last = c.last;
              return (
                <button key={c.id} onClick={() => pick(c.id)} className={`flex w-full items-center gap-3 pl-3 text-left transition-colors ${open === c.id ? "bg-[var(--wa-sel)]" : "hover:bg-[var(--wa-hover)]"} ${fresh ? "!bg-success-bg" : ""}`}>
                  <Avatar c={c} />
                  <div className="min-w-0 flex-1 border-b border-[var(--wa-line)] py-3 pr-3">
                    <div className="flex items-baseline justify-between gap-2">
                      <div className="truncate text-[16.5px] text-ink">{c.name}</div>
                      <div className={`shrink-0 text-[12px] ${c.unread ? "font-semibold text-[var(--wa-badge)]" : "text-[var(--wa-meta)]"}`}>{listTime(c.last_ts, now)}</div>
                    </div>
                    <div className="mt-0.5 flex items-center justify-between gap-2">
                      <div className={`flex min-w-0 items-center gap-1 truncate text-[14px] ${typing[c.id] ? "text-[var(--wa-badge)]" : "text-[var(--wa-meta)]"}`}>
                        {typing[c.id] ? "typing…" : <>
                          {last?.direction === "out" && <Ticks s={last.status} />}
                          <span className="truncate">{last?.kind === "link" ? `💳 Paytm request · ${inr(last.amount ?? 0)}` : last?.kind === "payment" ? `✅ ${last.text}` : last?.kind === "call" ? `📞 ${last.text}` : last?.text}</span>
                        </>}
                      </div>
                      {c.unread > 0 && <span className="flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full bg-[var(--wa-badge)] px-1.5 text-[12px] font-semibold text-white">{c.unread}</span>}
                    </div>
                  </div>
                </button>
              );
            })}
            <div className="flex items-center justify-center gap-1 py-6 text-[12px] text-[var(--wa-meta)]"><Icon d={I.lock} className="h-3 w-3" />Simulated chats for the demo. No real messages are sent.</div>
          </div>
          <a href="/calls" className="absolute bottom-5 right-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-[var(--wa-badge)] text-white shadow-lg md:hidden" title="Calls"><Icon d={I.phone} /></a>
        </section>

        {/* conversation */}
        <section className={`${open ? "flex" : "hidden md:flex"} min-w-0 flex-1 flex-col`}>
          {!chat ? (
            <div className="flex flex-1 flex-col items-center justify-center border-b-[6px] border-[var(--wa-badge)] bg-[var(--wa-panel)] p-8 text-center">
              <div className="text-6xl">💬</div>
              <div className="mt-5 text-[32px] font-light text-ink">Rahul General Stores</div>
              <div className="mt-3 max-w-md text-[14px] leading-5 text-[var(--wa-meta)]">When Rahul says “haan, link bhejo”, Munimji sends each customer a polite Paytm link here. Open a chat and tap <b>Pay with Paytm</b> to pay as the customer, or type as the customer to reply.</div>
              <div className="mt-8 flex items-center gap-1 text-[13px] text-[var(--wa-meta)]"><Icon d={I.lock} className="h-3.5 w-3.5" />Sandbox: no real WhatsApp messages or money</div>
            </div>
          ) : (
            <>
              <header className="flex items-center gap-3 bg-wa-head px-2 py-2 text-white md:bg-[var(--wa-panel)] md:px-4 md:text-ink">
                <button onClick={() => pick(null)} className="md:hidden"><Icon d={I.back} /></button>
                <Avatar c={chat} size={40} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[16px] font-medium">{chat.name}</div>
                  <div className={`truncate text-[12.5px] ${typing[chat.id] ? "text-white md:text-[var(--wa-badge)]" : "opacity-80 md:text-[var(--wa-meta)] md:opacity-100"}`}>{sub}</div>
                </div>
                {conv?.udhaar && (
                  <div className="hidden rounded-lg bg-white/15 px-2 py-1 text-right sm:block md:bg-surface">
                    <div className="text-[10px] opacity-80 md:text-[var(--wa-meta)] md:opacity-100">Udhaar open</div>
                    <div className="text-[13px] font-bold">{inr(conv.udhaar.amount)}</div>
                    {conv.udhaar.meta?.promise_date && <div className="text-[10px] font-semibold text-success">Promise {conv.udhaar.meta.promise_date}</div>}
                    {conv.udhaar.meta?.dispute && <div className="text-[10px] font-semibold text-danger">Disputed</div>}
                  </div>
                )}
                <div className="flex items-center gap-4 pl-1 md:text-[var(--wa-meta)]"><Icon d={I.video} /><a href="/calls" title="Munimji calls"><Icon d={I.phone} /></a><span className="hidden md:inline"><Icon d={I.search} /></span><Icon d={I.dots} /></div>
              </header>

              <div ref={scroll} className="min-h-0 flex-1 overflow-y-auto bg-wa-bg pb-3" style={{ backgroundImage: DOODLE }}>
                <div className="mx-auto my-3 flex max-w-[90%] justify-center md:max-w-[60%]">
                  <div className="flex items-start gap-1 rounded-lg bg-wa-pill px-3 py-1.5 text-center text-[12px] leading-4 text-ink shadow-sm"><Icon d={I.lock} className="mt-[1px] h-3 w-3 shrink-0" />Simulated chat for the Munimji demo. No real WhatsApp messages are sent.</div>
                </div>
                {msgs.map((m, i) => {
                  const dl = dayLabel(m.ts, now);
                  const prev = msgs[i - 1];
                  const head = !prev || dayLabel(prev.ts, now) !== dl;
                  const first = !prev || head || prev.direction !== m.direction || prev.direction === "system";
                  return (
                    <div key={m.id}>
                      {head && <div className="sticky top-1 z-10 my-2 flex justify-center"><span className="rounded-lg bg-surface px-3 py-1 text-[12.5px] uppercase text-[var(--wa-meta)] shadow-[0_1px_.5px_rgba(11,20,26,.13)]">{dl}</span></div>}
                      <Bubble m={m} chatId={chat.id} keep={keep} first={first} />
                    </div>
                  );
                })}
                {typing[chat.id] && <div className="mt-2 px-[4%] md:px-[7%]"><span className="inline-block rounded-lg rounded-tl-none bg-surface px-3 py-2 text-[13px] text-[var(--wa-meta)] shadow-sm">typing…</span></div>}
              </div>

              <div className="bg-[var(--wa-panel)] px-2 pb-[max(8px,env(safe-area-inset-bottom))] pt-1.5 md:px-4">
                <div className="mb-1 flex flex-wrap items-center gap-1.5 text-[11px]">
                  <span className="text-[var(--wa-meta)]">Demo · type as:</span>
                  <button onClick={() => setAs("customer")} className={`rounded-full px-2 py-0.5 font-semibold ${as === "customer" ? "bg-wa-head text-white" : "bg-surface text-ink"}`}>{chat.name.split(" ")[0]} (their phone)</button>
                  <button onClick={() => setAs("rahul")} className={`rounded-full px-2 py-0.5 font-semibold ${as === "rahul" ? "bg-wa-head text-white" : "bg-surface text-ink"}`}>Rahul (shop)</button>
                  {as === "customer" && conv?.udhaar && <span className="hidden text-[var(--wa-meta)] lg:inline">Try “kal de dunga”, “maine 600 cash diya tha”, “abhi paise nahi hai”</span>}
                </div>
                <div className="flex items-end gap-2">
                  <div className="flex min-h-[44px] flex-1 items-center gap-2 rounded-3xl bg-surface px-3 md:rounded-lg">
                    <Icon d={I.emoji} className="shrink-0 text-[var(--wa-meta)]" />
                    <input value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()}
                      placeholder={as === "customer" ? `Message as ${chat.name.split(" ")[0]}` : "Message"} className="min-w-0 flex-1 bg-transparent py-2 text-[15px] text-ink outline-none placeholder:text-[var(--wa-meta)]" />
                    <Icon d={I.clip} className="shrink-0 -rotate-45 text-[var(--wa-meta)]" />
                  </div>
                  <button onClick={send} className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-wa-head text-white md:bg-transparent md:text-[var(--wa-meta)]">
                    <Icon d={text.trim() ? I.send : I.mic} />
                  </button>
                </div>
              </div>
            </>
          )}
        </section>
      </div>
    </main>
  );
}

export default function Page() {
  return <Suspense fallback={<main className="p-6 text-muted">Loading chats…</main>}><ChatsInner /></Suspense>;
}
