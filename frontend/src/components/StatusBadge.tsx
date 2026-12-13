import type { ReportStatus, SessionStatus } from "@/lib/types";

const STYLES: Record<SessionStatus | ReportStatus, string> = {
  created: "bg-amber-50 text-amber-700 ring-amber-200",
  active: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  ended: "bg-slate-100 text-slate-700 ring-slate-200",
  failed: "bg-rose-50 text-rose-700 ring-rose-200",
  pending: "bg-sky-50 text-sky-700 ring-sky-200",
  completed: "bg-emerald-50 text-emerald-700 ring-emerald-200",
};

const LABELS: Record<SessionStatus | ReportStatus, string> = {
  created: "Waiting to join",
  active: "In progress",
  ended: "Ended",
  failed: "Failed",
  pending: "Report pending",
  completed: "Report ready",
};

export function StatusBadge({ status }: { status: SessionStatus | ReportStatus }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ${STYLES[status]}`}
    >
      {LABELS[status]}
    </span>
  );
}
