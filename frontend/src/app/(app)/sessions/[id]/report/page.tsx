import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { PageHeader } from "@/components/app/page-header";
import { ReportStatusCard } from "@/components/report/report-status-card";
import { ReportView } from "@/components/report/report-view";
import { RetryReport } from "@/components/report/retry-report";
import { Skeleton } from "@/components/ui/skeleton";
import { backendOrNull } from "@/lib/api/server";
import type { Community, Report, SessionDetail } from "@/lib/api/types";
import { formatDateTime } from "@/lib/format";

export const metadata: Metadata = { title: "Speaking report" };

function ReportBody({ session, report }: { session: SessionDetail; report: Report | null }) {
  const sessionOpen = session.status === "created" || session.status === "active";
  if (session.status === "failed") {
    return (
      <ReportStatusCard
        title="This session could not run"
        description="The voice room closed before the conversation finished, so there is no report."
        link={{ href: "/dashboard", label: "Back to dashboard" }}
      />
    );
  }
  if (!report && sessionOpen) {
    return (
      <ReportStatusCard
        waiting
        title="Finishing your session"
        description="The members are saying goodbye. Your report starts as soon as the room closes."
        link={{ href: `/sessions/${session.id}`, label: "Back to the room" }}
      />
    );
  }
  if (!report || report.status === "pending") {
    return (
      <ReportStatusCard
        waiting
        title="Your teacher is writing the report"
        description="This usually takes under a minute. The page updates by itself."
      />
    );
  }
  if (report.status === "failed") {
    const canRetry = report.retries_left > 0;
    return (
      <ReportStatusCard
        title="The report could not be written"
        description={
          canRetry
            ? "Something went wrong while scoring this session. Your transcript is still saved, so you can try again."
            : "It still could not be written after several tries. Your transcript is still saved."
        }
        action={canRetry ? <RetryReport sessionId={session.id} /> : undefined}
        link={{ href: "/dashboard", label: "Back to dashboard" }}
      />
    );
  }
  return <ReportView report={report} messages={session.messages} />;
}

async function SessionReport({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const session = await backendOrNull<SessionDetail>(`/sessions/${id}`);
  if (!session) {
    notFound();
  }
  const [report, community] = await Promise.all([
    backendOrNull<Report>(`/sessions/${id}/report`),
    backendOrNull<Community>(`/communities/${session.community_id}`),
  ]);
  return (
    <>
      <PageHeader
        title="Speaking report"
        description={`${community?.name ?? "Session"} · ${formatDateTime(session.created_at)}`}
      />
      <ReportBody session={session} report={report} />
    </>
  );
}

export default function ReportPage({ params }: PageProps<"/sessions/[id]/report">) {
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <SessionReport params={params} />
    </Suspense>
  );
}
