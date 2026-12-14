import type { Metadata } from "next";
import { Suspense } from "react";

import { PageHeader } from "@/components/app/page-header";
import { DashboardSkeleton } from "@/components/dashboard/dashboard-skeleton";
import { SessionTable } from "@/components/dashboard/session-table";
import { StartSessionCard } from "@/components/dashboard/start-session-card";
import { SummaryCards } from "@/components/dashboard/summary-cards";
import { FadeIn } from "@/components/motion/fade-in";
import { allowanceNotice } from "@/lib/allowance";
import { backend } from "@/lib/api/server";
import type { Community, PracticeSession, ReportSummary, SessionAllowance } from "@/lib/api/types";

export const metadata: Metadata = { title: "Dashboard" };

async function DashboardContent() {
  const [communities, sessions, reports, allowance] = await Promise.all([
    backend<Community[]>("/communities"),
    backend<PracticeSession[]>("/sessions"),
    backend<ReportSummary[]>("/reports?limit=100"),
    backend<SessionAllowance>("/sessions/allowance"),
  ]);
  const openSession = sessions.find(
    (session) => session.status === "created" || session.status === "active",
  );
  return (
    <div className="space-y-6">
      <SummaryCards sessions={sessions} reports={reports} />
      <FadeIn delay={0.15}>
        <StartSessionCard
          communities={communities}
          openSession={openSession}
          allowance={allowanceNotice(allowance, new Date())}
        />
      </FadeIn>
      <FadeIn delay={0.25}>
        <SessionTable sessions={sessions} communities={communities} reports={reports} />
      </FadeIn>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <>
      <PageHeader title="Dashboard" description="Practise, then see how your speaking grows." />
      <Suspense fallback={<DashboardSkeleton />}>
        <DashboardContent />
      </Suspense>
    </>
  );
}
