"use client";

import { AudioLinesIcon, ClockIcon } from "lucide-react";
import Link from "next/link";
import { useActionState, useState } from "react";

import { createFromTemplate } from "@/app/(app)/communities/actions";
import { startSession } from "@/app/(app)/sessions/actions";
import { FormAlert } from "@/components/forms/form-alert";
import { MotionButton } from "@/components/motion/motion-button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Field, FieldLabel } from "@/components/ui/field";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { IDLE } from "@/lib/action-state";
import type { AllowanceNotice } from "@/lib/allowance";
import type { Community, PracticeSession } from "@/lib/api/types";
import { MIN_MEMBERS } from "@/lib/validation/community";

type StartSessionCardProps = {
  communities: Community[];
  openSession: PracticeSession | undefined;
  allowance: AllowanceNotice;
};

function OpenSessionNotice({ session }: { session: PracticeSession }) {
  return (
    <p className="text-sm text-muted-foreground">
      You already have a session open.{" "}
      <Link href={`/sessions/${session.id}`} className="font-medium text-primary hover:underline">
        Go back to it
      </Link>
    </p>
  );
}

function CreateStarterCommunity() {
  const [state, formAction, pending] = useActionState(createFromTemplate, IDLE);
  return (
    <form action={formAction} className="space-y-4">
      <p className="text-sm text-muted-foreground">
        You need a community to talk with. Start with TechTalk: Alex, a senior software engineer,
        and Sarah, a product manager.
      </p>
      <input type="hidden" name="template_key" value="techtalk" />
      <FormAlert message={state.error} />
      <div className="flex gap-2">
        <Button type="submit" disabled={pending}>
          {pending ? "Creating…" : "Create the TechTalk community"}
        </Button>
        <Button variant="outline" asChild>
          <Link href="/communities/new">Build your own</Link>
        </Button>
      </div>
    </form>
  );
}

function ChooseCommunity({
  communities,
  allowance,
}: {
  communities: Community[];
  allowance: AllowanceNotice;
}) {
  const [state, formAction, pending] = useActionState(startSession, IDLE);
  const [chosenId, setChosenId] = useState(communities[0].id);
  const chosen = communities.find((community) => community.id === chosenId) ?? communities[0];
  const tooFewMembers = chosen.members.length < MIN_MEMBERS;

  return (
    <form action={formAction} className="space-y-4">
      <Field>
        <FieldLabel htmlFor="community_id">Community</FieldLabel>
        <Select name="community_id" value={chosenId} onValueChange={setChosenId}>
          <SelectTrigger id="community_id" className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {communities.map((community) => (
              <SelectItem key={community.id} value={community.id}>
                {community.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>
      <p className="text-sm text-muted-foreground">
        {chosen.session_minutes} minutes with{" "}
        {chosen.members.map((member) => `${member.name} (${member.role})`).join(", ") ||
          "no members yet"}
      </p>
      {tooFewMembers && (
        <FormAlert
          message={`${chosen.name} needs at least ${MIN_MEMBERS} AI members before you can start.`}
        />
      )}
      {allowance.blocked && (
        <Alert data-testid="session-limit">
          <ClockIcon />
          <AlertDescription>{allowance.blocked}</AlertDescription>
        </Alert>
      )}
      <FormAlert message={state.error} />
      <div className="flex flex-wrap items-center gap-3">
        <MotionButton
          type="submit"
          size="lg"
          className="h-10 px-5"
          disabled={pending || tooFewMembers || Boolean(allowance.blocked)}
        >
          <AudioLinesIcon data-icon="inline-start" />
          {pending ? "Starting…" : "Start session"}
        </MotionButton>
        {allowance.summary && (
          <p className="text-sm text-muted-foreground" data-testid="session-allowance">
            {allowance.summary}
          </p>
        )}
      </div>
    </form>
  );
}

export function StartSessionCard({ communities, openSession, allowance }: StartSessionCardProps) {
  return (
    <Card className="overflow-hidden pt-0">
      <CardHeader className="relative overflow-hidden bg-linear-to-br from-arctic-600 via-arctic-700 to-arctic-800 py-6 text-white">
        <div className="absolute -top-16 -right-10 size-48 rounded-full bg-arctic-400/30 blur-2xl" />
        <CardTitle className="relative text-xl">Start a practice session</CardTitle>
        <CardDescription className="relative text-arctic-100">
          Talk with your AI community. Your teacher listens quietly.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {openSession ? (
          <OpenSessionNotice session={openSession} />
        ) : communities.length === 0 ? (
          <CreateStarterCommunity />
        ) : (
          <ChooseCommunity communities={communities} allowance={allowance} />
        )}
      </CardContent>
    </Card>
  );
}
