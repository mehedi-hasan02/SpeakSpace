"use client";

import { useEffect, useState } from "react";

import { ErrorMessage } from "@/components/ErrorMessage";
import { SessionList } from "@/components/SessionList";
import { StartSessionCard } from "@/components/StartSessionCard";
import { ApiError } from "@/lib/api";
import type { Community, PracticeSession, ReportSummary } from "@/lib/types";
import { useBackend, type Backend } from "@/lib/useBackend";

type DashboardData = {
  communities: Community[];
  sessions: PracticeSession[];
  reports: ReportSummary[];
};

const OPEN_STATUSES = new Set(["created", "active"]);

async function fetchDashboard(backend: Backend): Promise<DashboardData> {
  const [communities, sessions, reports] = await Promise.all([
    backend<Community[]>("/communities"),
    backend<PracticeSession[]>("/sessions"),
    backend<ReportSummary[]>("/reports?limit=100"),
  ]);
  return { communities, sessions, reports };
}

export function Dashboard() {
  const backend = useBackend();
  const [version, setVersion] = useState(0);
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    fetchDashboard(backend).then(
      (loaded) => current && setData(loaded),
      (failure: unknown) =>
        current &&
        setError(
          failure instanceof ApiError ? failure.message : "Could not load your dashboard.",
        ),
    );
    return () => {
      current = false;
    };
  }, [backend, version]);

  if (error) {
    return <ErrorMessage message={error} />;
  }
  if (!data) {
    return <p className="text-sm text-slate-500">Loading your dashboard…</p>;
  }

  return (
    <div className="space-y-8">
      <StartSessionCard
        backend={backend}
        communities={data.communities}
        openSession={data.sessions.find((session) => OPEN_STATUSES.has(session.status))}
        onCommunityCreated={() => setVersion((value) => value + 1)}
      />
      <SessionList
        sessions={data.sessions}
        communities={data.communities}
        reports={data.reports}
      />
    </div>
  );
}
