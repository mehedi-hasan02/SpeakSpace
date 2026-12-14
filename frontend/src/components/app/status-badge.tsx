import { Badge } from "@/components/ui/badge";
import type { ReportStatus, SessionStatus } from "@/lib/api/types";
import { cn } from "@/lib/utils";

type BadgeStyle = { label: string; className: string };

const SESSION_STYLES: Record<SessionStatus, BadgeStyle> = {
  created: { label: "Waiting to join", className: "bg-warning-soft text-warning" },
  active: { label: "In progress", className: "bg-success-soft text-success" },
  ended: { label: "Ended", className: "bg-muted text-muted-foreground" },
  failed: { label: "Failed", className: "bg-danger-soft text-danger" },
};

const REPORT_STYLES: Record<ReportStatus, BadgeStyle> = {
  pending: { label: "Report pending", className: "bg-accent text-accent-foreground" },
  completed: { label: "Report ready", className: "bg-success-soft text-success" },
  failed: { label: "Report failed", className: "bg-danger-soft text-danger" },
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
