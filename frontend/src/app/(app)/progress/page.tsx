import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { PageHeader } from "@/components/app/page-header";
import { Stagger, StaggerItem } from "@/components/motion/stagger";
import { ProgressChart } from "@/components/progress/progress-chart";
import { RecentReports } from "@/components/progress/recent-reports";
import { SkillTrends } from "@/components/progress/skill-trends";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { backend } from "@/lib/api/server";
import type { Progress, ReportSummary } from "@/lib/api/types";
import { progressRows } from "@/lib/progress";

export const metadata: Metadata = { title: "Progress" };

function NoProgressYet() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>No scored sessions yet</CardTitle>
        <CardDescription>
          Finish a session and your teacher&apos;s scores will start a chart here. Trends appear
          after two scored sessions.
        </CardDescription>
      </CardHeader>
      <CardFooter>
        <Button asChild>
          <Link href="/dashboard">Start a session</Link>
        </Button>
      </CardFooter>
    </Card>
  );
}

async function ProgressContent() {
  const [progress, reports] = await Promise.all([
    backend<Progress>("/progress"),
    backend<ReportSummary[]>("/reports?limit=10"),
  ]);
  if (progress.sessions_evaluated === 0) {
    return <NoProgressYet />;
  }
  return (
    <Stagger className="space-y-6" gap={0.1}>
      <StaggerItem className="grid gap-4 sm:grid-cols-2">
        <Card>
          <CardHeader>
            <CardDescription>Sessions with a report</CardDescription>
            <CardTitle className="text-3xl tabular-nums" data-testid="sessions-evaluated">
              {progress.sessions_evaluated}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Minutes you spoke</CardDescription>
            <CardTitle className="text-3xl tabular-nums">{progress.speaking_minutes}</CardTitle>
          </CardHeader>
        </Card>
      </StaggerItem>
      <StaggerItem>
        <SkillTrends progress={progress} />
      </StaggerItem>
      <StaggerItem>
        <ProgressChart rows={progressRows(progress)} />
      </StaggerItem>
      <StaggerItem>
        <RecentReports reports={reports} />
      </StaggerItem>
    </Stagger>
  );
}

export default function ProgressPage() {
  return (
    <>
      <PageHeader title="Progress" description="How your speaking changes from session to session." />
      <Suspense fallback={<Skeleton className="h-96" />}>
        <ProgressContent />
      </Suspense>
    </>
  );
}
