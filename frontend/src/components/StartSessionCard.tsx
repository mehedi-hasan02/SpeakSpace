"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/Button";
import { ErrorMessage } from "@/components/ErrorMessage";
import { ApiError } from "@/lib/api";
import type { Community, PracticeSession } from "@/lib/types";
import type { Backend } from "@/lib/useBackend";

type StartSessionCardProps = {
  backend: Backend;
  communities: Community[];
  openSession: PracticeSession | undefined;
  onCommunityCreated: () => void;
};

const STARTER_TEMPLATE = "techtalk";

export function StartSessionCard({
  backend,
  communities,
  openSession,
  onCommunityCreated,
}: StartSessionCardProps) {
  const router = useRouter();
  const [chosenId, setChosenId] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const community = communities.find((item) => item.id === chosenId) ?? communities[0];

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  function createStarterCommunity() {
    return run(async () => {
      await backend("/communities/from-template", "POST", {
        template_key: STARTER_TEMPLATE,
      });
      onCommunityCreated();
    });
  }

  function startSession() {
    return run(async () => {
      const session = await backend<PracticeSession>("/sessions", "POST", {
        community_id: community.id,
      });
      router.push(`/sessions/${session.id}`);
    });
  }

  return (
    <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <h2 className="text-lg font-semibold">Start a practice session</h2>

      {openSession ? (
        <p className="mt-2 text-sm text-slate-600">
          You already have a session open.{" "}
          <Link
            href={`/sessions/${openSession.id}`}
            className="font-medium text-indigo-600 hover:underline"
          >
            Go to your open session
          </Link>
        </p>
      ) : communities.length === 0 ? (
        <div className="mt-2 space-y-4">
          <p className="text-sm text-slate-600">
            You need a community to talk with. Start with TechTalk: Alex, a senior software
            engineer, and Sarah, a product manager.
          </p>
          <Button onClick={createStarterCommunity} disabled={busy}>
            {busy ? "Creating…" : "Create the TechTalk community"}
          </Button>
        </div>
      ) : (
        <div className="mt-4 space-y-4">
          <label htmlFor="community" className="block text-sm font-medium text-slate-700">
            Community
            <select
              id="community"
              value={community.id}
              onChange={(event) => setChosenId(event.target.value)}
              className="mt-1 block w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 shadow-sm"
            >
              {communities.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <p className="text-sm text-slate-600">
            {community.session_minutes} minutes with{" "}
            {community.members.map((member) => `${member.name} (${member.role})`).join(" and ")}
          </p>
          <Button onClick={startSession} disabled={busy}>
            {busy ? "Starting…" : "Start session"}
          </Button>
        </div>
      )}

      <div className="mt-4">
        <ErrorMessage message={error} />
      </div>
    </section>
  );
}
