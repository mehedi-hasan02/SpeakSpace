import { HeadphonesIcon, MicIcon, TimerIcon } from "lucide-react";

import { FormAlert } from "@/components/forms/form-alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { Member } from "@/lib/api/types";

type BeforeJoinProps = {
  communityName: string;
  members: Member[];
  plannedMinutes: number;
  joining: boolean;
  error: string | null;
  onJoin: () => void;
};

export function BeforeJoin({
  communityName,
  members,
  plannedMinutes,
  joining,
  error,
  onJoin,
}: BeforeJoinProps) {
  return (
    <Card className="mx-auto max-w-xl">
      <CardHeader>
        <CardTitle>Ready to talk with {communityName}?</CardTitle>
        <CardDescription>
          {members.map((member) => `${member.name} (${member.role})`).join(", ")} will talk with
          you. Your teacher only listens and writes a report afterwards.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="space-y-3 text-sm text-muted-foreground">
          <li className="flex items-center gap-3">
            <TimerIcon className="size-4 shrink-0" />
            The session lasts about {plannedMinutes} minutes and ends by itself.
          </li>
          <li className="flex items-center gap-3">
            <MicIcon className="size-4 shrink-0" />
            Your browser will ask to use the microphone. Speak whenever you like.
          </li>
          <li className="flex items-center gap-3">
            <HeadphonesIcon className="size-4 shrink-0" />
            Headphones stop the members from hearing themselves.
          </li>
        </ul>
        <div className="mt-4">
          <FormAlert message={error ?? undefined} />
        </div>
      </CardContent>
      <CardFooter>
        <Button size="lg" onClick={onJoin} disabled={joining}>
          <MicIcon data-icon="inline-start" />
          {joining ? "Joining…" : "Join and unmute"}
        </Button>
      </CardFooter>
    </Card>
  );
}
