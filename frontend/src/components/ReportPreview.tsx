import { StatusBadge } from "@/components/StatusBadge";
import { formatScore } from "@/lib/format";
import type { Report, Scores } from "@/lib/types";

const SKILLS: { key: keyof Scores; label: string }[] = [
  { key: "grammar", label: "Grammar" },
  { key: "vocabulary", label: "Vocabulary" },
  { key: "coherence", label: "Coherence" },
  { key: "fluency", label: "Fluency" },
];

function hasAnyScore(scores: Scores): boolean {
  return Object.values(scores).some((score) => score !== null);
}

export function ReportPreview({ report }: { report: Report | null }) {
  if (!report) {
    return <p className="text-sm text-slate-600">No report for this session.</p>;
  }
  if (report.status === "pending") {
    return (
      <p className="text-sm text-slate-600">
        <StatusBadge status="pending" /> Your teacher is preparing the report. This page updates by
        itself.
      </p>
    );
  }
  if (report.status === "failed") {
    return (
      <p className="text-sm text-rose-700">We could not create a report for this session.</p>
    );
  }
  if (!hasAnyScore(report.scores)) {
    return (
      <p className="text-sm text-slate-600">
        There was not enough of your speech in this session to score it fairly.
      </p>
    );
  }
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        <div className="rounded-xl bg-indigo-50 p-4 text-center">
          <p className="text-xs font-medium text-indigo-700">Overall</p>
          <p className="mt-1 text-3xl font-semibold text-indigo-700">
            {formatScore(report.scores.overall)}
          </p>
        </div>
        {SKILLS.map((skill) => (
          <div key={skill.key} className="rounded-xl bg-slate-50 p-4 text-center">
            <p className="text-xs font-medium text-slate-500">{skill.label}</p>
            <p className="mt-1 text-2xl font-semibold">{formatScore(report.scores[skill.key])}</p>
          </div>
        ))}
      </div>
      {report.summary && <p className="text-sm text-slate-700">{report.summary}</p>}
      <p className="text-xs text-slate-500">
        Pronunciation is not scored, because no audio is stored.
      </p>
    </div>
  );
}
