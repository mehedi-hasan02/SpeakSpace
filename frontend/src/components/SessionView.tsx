"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { Button } from "@/components/Button";
import { ErrorMessage } from "@/components/ErrorMessage";
import { ReportPreview } from "@/components/ReportPreview";
import { StatusBadge } from "@/components/StatusBadge";
import { ApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { Community, PracticeSession, Report } from "@/lib/types";
import { useBackend, type Backend } from "@/lib/useBackend";

type SessionData = {
  session: PracticeSession;
  community: Community | null;
  report: Report | null;
};

const REPORT_POLL_MS = 5000;

async function orNullWhenMissing<T>(request: Promise<T>): Promise<T | null> {
  try {
    return await request;
  } catch (failure) {
    if (failure instanceof ApiError && failure.status === 404) {
      return null;
    }
    throw failure;
  }
}

function isOpen(session: PracticeSession): boolean {
  return session.status === "created" || session.status === "active";
}

async function fetchSession(backend: Backend, sessionId: string): Promise<SessionData> {
  const session = await backend<PracticeSession>(`/sessions/${sessionId}`);
  const [community, report] = await Promise.all([
    orNullWhenMissing(backend<Community>(`/communities/${session.community_id}`)),
    isOpen(session)
      ? Promise.resolve(null)
      : orNullWhenMissing(backend<Report>(`/sessions/${sessionId}/report`)),
  ]);
  return { session, community, report };
}

export function SessionView() {
  const { id } = useParams<{ id: string }>();
  const backend = useBackend();
  const [version, setVersion] = useState(0);
  const [data, setData] = useState<SessionData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ending, setEnding] = useState(false);

  useEffect(() => {
    let current = true;
    fetchSession(backend, id).then(
      (loaded) => current && setData(loaded),
      (failure: unknown) =>
        current &&
        setError(failure instanceof ApiError ? failure.message : "Could not load this session."),
    );
    return () => {
      current = false;
    };
  }, [backend, id, version]);

  const waitingForReport = data?.report?.status === "pending";
  useEffect(() => {
    if (!waitingForReport) {
      return;
    }
    const timer = setTimeout(() => setVersion((value) => value + 1), REPORT_POLL_MS);
    return () => clearTimeout(timer);
  }, [waitingForReport, version]);

  async function endSession() {
    setEnding(true);
    try {
      await backend(`/sessions/${id}/end`, "POST");
      setVersion((value) => value + 1);
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : "Could not end the session.");
    } finally {
      setEnding(false);
    }
  }

  if (error) {
    return <ErrorMessage message={error} />;
  }
  if (!data) {
    return <p className="text-sm text-slate-500">Loading the session…</p>;
  }

  const { session, community, report } = data;
  return (
    <div className="space-y-8">
      <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold">{community?.name ?? "Practice session"}</h2>
            <p className="mt-1 text-sm text-slate-600">
              {session.planned_minutes} minutes
              {community &&
                ` with ${community.members.map((member) => member.name).join(" and ")}`}
            </p>
          </div>
          <StatusBadge status={session.status} />
        </div>
        <dl className="mt-6 grid grid-cols-1 gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-slate-500">Created</dt>
            <dd className="font-medium">{formatDateTime(session.created_at)}</dd>
          </div>
          <div>
            <dt className="text-slate-500">Started</dt>
            <dd className="font-medium">{formatDateTime(session.started_at)}</dd>
          </div>
          <div>
            <dt className="text-slate-500">Ended</dt>
            <dd className="font-medium">{formatDateTime(session.ended_at)}</dd>
          </div>
        </dl>
        {isOpen(session) && (
          <div className="mt-6 flex flex-wrap items-center gap-4 border-t border-slate-100 pt-6">
            <p className="flex-1 text-sm text-slate-600">
              The voice room is not available in the web app yet.
            </p>
            <Button variant="danger" onClick={endSession} disabled={ending}>
              {ending ? "Ending…" : "End session"}
            </Button>
          </div>
        )}
      </section>

      {!isOpen(session) && (
        <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <h2 className="mb-4 text-lg font-semibold">Speaking report</h2>
          <ReportPreview report={report} />
        </section>
      )}

      <Link href="/dashboard" className="text-sm font-medium text-indigo-600 hover:underline">
        ← Back to dashboard
      </Link>
    </div>
  );
}
