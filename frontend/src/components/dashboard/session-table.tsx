import Link from "next/link";

import { ReportStatusBadge, SessionStatusBadge } from "@/components/app/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Community, PracticeSession, ReportSummary } from "@/lib/api/types";
import { formatDateTime, formatScore } from "@/lib/format";

type SessionTableProps = {
  sessions: PracticeSession[];
  communities: Community[];
  reports: ReportSummary[];
};

function sessionLink(session: PracticeSession): string {
  const open = session.status === "created" || session.status === "active";
  return open ? `/sessions/${session.id}` : `/sessions/${session.id}/report`;
}

export function SessionTable({ sessions, communities, reports }: SessionTableProps) {
  const communityNames = new Map(communities.map((community) => [community.id, community.name]));
  const reportsBySession = new Map(reports.map((report) => [report.session_id, report]));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Your sessions</CardTitle>
      </CardHeader>
      <CardContent className="px-0">
        {sessions.length === 0 ? (
          <p className="px-6 text-sm text-muted-foreground">No sessions yet. Start one above.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-y bg-muted/50 text-muted-foreground">
              <tr>
                <th className="px-6 py-2.5 font-medium">Date</th>
                <th className="px-6 py-2.5 font-medium">Community</th>
                <th className="px-6 py-2.5 font-medium">Session</th>
                <th className="px-6 py-2.5 font-medium">Report</th>
                <th className="px-6 py-2.5 text-right font-medium">Overall</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {sessions.map((session) => {
                const report = reportsBySession.get(session.id);
                return (
                  <tr key={session.id} className="hover:bg-muted/40">
                    <td className="px-6 py-3">
                      <Link
                        href={sessionLink(session)}
                        className="font-medium text-primary hover:underline"
                      >
                        {formatDateTime(session.created_at)}
                      </Link>
                    </td>
                    <td className="px-6 py-3">
                      {communityNames.get(session.community_id) ?? "Deleted community"}
                    </td>
                    <td className="px-6 py-3">
                      <SessionStatusBadge status={session.status} />
                    </td>
                    <td className="px-6 py-3">
                      {report ? <ReportStatusBadge status={report.status} /> : "—"}
                    </td>
                    <td className="px-6 py-3 text-right font-semibold tabular-nums">
                      {formatScore(report?.scores.overall)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </CardContent>
    </Card>
  );
}
