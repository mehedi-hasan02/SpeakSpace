import type { Metadata } from "next";

import { AppHeader } from "@/components/AppHeader";
import { Dashboard } from "@/components/Dashboard";

export const metadata: Metadata = { title: "Dashboard · SpeakSpace" };

export default function DashboardPage() {
  return (
    <>
      <AppHeader />
      <main className="mx-auto max-w-5xl px-6 py-10">
        <h1 className="mb-8 text-2xl font-semibold">Dashboard</h1>
        <Dashboard />
      </main>
    </>
  );
}
