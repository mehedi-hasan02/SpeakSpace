import type { Metadata } from "next";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { Suspense } from "react";

import { PageHeader } from "@/components/app/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { VoiceRoom } from "@/components/voice/voice-room";
import { backendOrNull } from "@/lib/api/server";
import type { Community, PracticeSession } from "@/lib/api/types";

export const metadata: Metadata = { title: "Voice session" };

function FailedSession() {
  return (
    <Card className="mx-auto max-w-xl">
      <CardHeader>
        <CardTitle>This session could not run</CardTitle>
        <CardDescription>
          The voice room closed before the conversation could finish, so there is no report. Nothing
          was lost; you can start a new session.
        </CardDescription>
      </CardHeader>
      <CardFooter>
        <Button asChild>
          <Link href="/dashboard">Back to dashboard</Link>
        </Button>
      </CardFooter>
    </Card>
  );
}

async function SessionRoom({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const session = await backendOrNull<PracticeSession>(`/sessions/${id}`);
  if (!session) {
    notFound();
  }
  if (session.status === "ended") {
    redirect(`/sessions/${id}/report`);
  }
  const community = await backendOrNull<Community>(`/communities/${session.community_id}`);
  return (
    <>
      <PageHeader
        title={community?.name ?? "Voice session"}
        description="Speak naturally. The members take turns and wait for you."
      />
      {session.status === "failed" ? (
        <FailedSession />
      ) : (
        <VoiceRoom
          sessionId={session.id}
          communityName={community?.name ?? "your community"}
          members={community?.members ?? []}
          plannedMinutes={session.planned_minutes}
        />
      )}
    </>
  );
}

export default function SessionPage({ params }: PageProps<"/sessions/[id]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <SessionRoom params={params} />
    </Suspense>
  );
}
