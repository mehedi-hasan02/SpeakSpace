import { Badge } from "@/components/ui/badge";
import type { ReportStatus, SessionStatus } from "@/lib/api/types";
import { cn } from "@/lib/utils";

type BadgeStyle = { label: string; className: string };

const SESSION_STYLES: Record<SessionStatus, BadgeStyle> = {
  created: { label: "Waiting to join", className: "bg-amber-100 text-amber-800" },
  active: { label: "In progress", className: "bg-emerald-100 text-emerald-800" },
  ended: { label: "Ended", className: "bg-muted text-muted-foreground" },
  failed: { label: "Failed", className: "bg-red-100 text-red-800" },
};

const REPORT_STYLES: Record<ReportStatus, BadgeStyle> = {
  pending: { label: "Report pending", className: "bg-sky-100 text-sky-800" },
  completed: { label: "Report ready", className: "bg-emerald-100 text-emerald-800" },
  failed: { label: "Report failed", className: "bg-red-100 text-red-800" },
};

function StyledBadge({ style }: { style: BadgeStyle }) {
  return (
    <Badge variant="secondary" className={cn("font-medium", style.className)}>
      {style.label}
    </Badge>
  );
}

export function SessionStatusBadge({ status }: { status: SessionStatus }) {
  return <StyledBadge style={SESSION_STYLES[status]} />;
}

export function ReportStatusBadge({ status }: { status: ReportStatus }) {
  return <StyledBadge style={REPORT_STYLES[status]} />;
}
