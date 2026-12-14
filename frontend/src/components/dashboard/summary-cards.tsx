import { FileCheckIcon, MicIcon, TrophyIcon } from "lucide-react";

import { HoverLift } from "@/components/motion/hover-lift";
import { Stagger, StaggerItem } from "@/components/motion/stagger";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { PracticeSession, ReportSummary } from "@/lib/api/types";
import { formatScore } from "@/lib/format";

type SummaryCardsProps = {
  sessions: PracticeSession[];
  reports: ReportSummary[];
};

export function SummaryCards({ sessions, reports }: SummaryCardsProps) {
  const completed = reports.filter((report) => report.status === "completed");
  const latest = completed.find((report) => report.scores.overall !== null);
  const items = [
    { label: "Sessions", value: String(sessions.length), icon: MicIcon },
    { label: "Reports ready", value: String(completed.length), icon: FileCheckIcon },
    { label: "Latest overall score", value: formatScore(latest?.scores.overall), icon: TrophyIcon },
  ];
  return (
    <Stagger className="grid gap-4 sm:grid-cols-3">
      {items.map(({ label, value, icon: Icon }) => (
        <StaggerItem key={label}>
          <HoverLift>
            <Card>
              <CardHeader className="flex flex-row items-center gap-4">
                <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-arctic-50 text-primary ring-1 ring-arctic-100">
                  <Icon className="size-5" />
                </span>
                <div>
                  <CardDescription>{label}</CardDescription>
                  <CardTitle className="text-3xl tabular-nums">{value}</CardTitle>
                </div>
              </CardHeader>
            </Card>
          </HoverLift>
        </StaggerItem>
      ))}
    </Stagger>
  );
}
