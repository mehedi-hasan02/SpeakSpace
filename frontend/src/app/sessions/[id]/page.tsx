import type { Metadata } from "next";
import { Suspense } from "react";

import { AppHeader } from "@/components/AppHeader";
import { SessionView } from "@/components/SessionView";

export const metadata: Metadata = { title: "Session · SpeakSpace" };

export default function SessionPage() {
  return (
    <>
      <AppHeader />
      <main className="mx-auto max-w-5xl px-6 py-10">
        <h1 className="mb-8 text-2xl font-semibold">Practice session</h1>
        <Suspense fallback={<p className="text-sm text-slate-500">Loading the session…</p>}>
          <SessionView />
        </Suspense>
      </main>
    </>
  );
}
