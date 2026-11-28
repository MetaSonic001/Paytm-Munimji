import { Suspense } from "react";
import PayClient from "./pay-client";

export default function Page() {
  return (
    <Suspense fallback={<main className="mx-auto min-h-screen max-w-md p-6 text-muted">Loading…</main>}>
      <PayClient />
    </Suspense>
  );
}
