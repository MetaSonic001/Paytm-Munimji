import Link from "next/link";

const items = [
  { href: "/soundbox", t: "Soundbox", d: "The shop's Paytm Soundbox with Munimji's voice. Open on the laptop next to the speaker." },
  { href: "/console", t: "Paytm & Lender console", d: "Portfolio health, explainable diagnoses, lender decisions, impact and live agent trace." },
];

export default function Home() {
  return (
    <main className="mx-auto max-w-3xl p-6 sm:p-10">
      <div className="text-sm font-bold text-blue">PAYTM BUILD FOR INDIA · TRACK 3</div>
      <h1 className="mt-2 text-4xl font-black text-navy">Munimji</h1>
      <p className="mt-2 text-lg text-muted">AI cash-flow manager for India&apos;s small shops, on the Paytm Soundbox.</p>
      <div className="mt-8 grid gap-4 sm:grid-cols-2">
        {items.map((i) => (
          <Link key={i.href} href={i.href} className="card block p-5 transition hover:-translate-y-0.5">
            <div className="text-xl font-extrabold text-ink">{i.t} →</div>
            <p className="mt-1 text-sm text-muted">{i.d}</p>
          </Link>
        ))}
      </div>
      <p className="mt-8 text-sm text-muted">Merchant experience: the Munimji Expo app on the phone. Customer pay links open at <code>/pay/&lt;id&gt;</code>.</p>
    </main>
  );
}
