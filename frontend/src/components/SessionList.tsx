import Link from "next/link";

import { StatusBadge } from "@/components/StatusBadge";
import { formatDateTime, formatScore } from "@/lib/format";
import type { Community, PracticeSession, ReportSummary } from "@/lib/types";

type SessionListProps = {
  sessions: PracticeSession[];
  communities: Community[];
  reports: ReportSummary[];
};

export function SessionList({ sessions, communities, reports }: SessionListProps) {
  const communityNames = new Map(communities.map((item) => [item.id, item.name]));
  const reportsBySession = new Map(reports.map((report) => [report.session_id, report]));

  return (
    <section className="rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
      <h2 className="px-6 pt-6 text-lg font-semibold">Your sessions</h2>
      {sessions.length === 0 ? (
        <p className="px-6 pt-2 pb-6 text-sm text-slate-600">
          No sessions yet. Start one above.
        </p>
      ) : (
        <table className="mt-4 w-full text-left text-sm">
          <thead className="border-y border-slate-200 bg-slate-50 text-slate-500">
            <tr>
              <th className="px-6 py-3 font-medium">Date</th>
              <th className="px-6 py-3 font-medium">Community</th>
              <th className="px-6 py-3 font-medium">Status</th>
              <th className="px-6 py-3 font-medium">Report</th>
              <th className="px-6 py-3 text-right font-medium">Overall</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {sessions.map((session) => {
              const report = reportsBySession.get(session.id);
              return (
                <tr key={session.id} className="hover:bg-slate-50">
                  <td className="px-6 py-3">
                    <Link
                      href={`/sessions/${session.id}`}
                      className="font-medium text-indigo-600 hover:underline"
                    >
                      {formatDateTime(session.created_at)}
                    </Link>
                  </td>
                  <td className="px-6 py-3">
                    {communityNames.get(session.community_id) ?? "Deleted community"}
                  </td>
                  <td className="px-6 py-3">
                    <StatusBadge status={session.status} />
                  </td>
                  <td className="px-6 py-3">
                    {report ? <StatusBadge status={report.status} /> : "—"}
                  </td>
                  <td className="px-6 py-3 text-right font-semibold">
                    {formatScore(report?.scores.overall ?? null)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
