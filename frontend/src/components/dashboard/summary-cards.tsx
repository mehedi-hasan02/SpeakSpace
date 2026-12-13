import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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
    { label: "Sessions", value: String(sessions.length) },
    { label: "Reports ready", value: String(completed.length) },
    { label: "Latest overall score", value: formatScore(latest?.scores.overall) },
  ];
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {items.map((item) => (
        <Card key={item.label}>
          <CardHeader>
            <CardDescription>{item.label}</CardDescription>
            <CardTitle className="text-3xl tabular-nums">{item.value}</CardTitle>
          </CardHeader>
          <CardContent />
        </Card>
      ))}
    </div>
  );
}
