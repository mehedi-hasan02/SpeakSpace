import Link from "next/link";

import { ReportStatusBadge } from "@/components/app/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { ReportSummary } from "@/lib/api/types";
import { formatDateTime, formatScore } from "@/lib/format";

export function RecentReports({ reports }: { reports: ReportSummary[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent reports</CardTitle>
      </CardHeader>
      <CardContent>
        <ul className="divide-y text-sm">
          {reports.map((report) => (
            <li key={report.id} className="flex items-center justify-between gap-4 py-3">
              <Link
                href={`/sessions/${report.session_id}/report`}
                className="font-medium text-primary hover:underline"
              >
                {report.community_name} · {formatDateTime(report.session_started_at)}
              </Link>
              <div className="flex items-center gap-3">
                <ReportStatusBadge status={report.status} />
                <span className="w-8 text-right font-semibold tabular-nums">
                  {formatScore(report.scores.overall)}
                </span>
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
