import { AudioLinesIcon, HeadphonesIcon, MicIcon, TimerIcon } from "lucide-react";

import { AvatarStack } from "@/components/app/member-avatar";
import { FormAlert } from "@/components/forms/form-alert";
import { MotionButton } from "@/components/motion/motion-button";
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
    <Card className="mx-auto max-w-xl shadow-lg shadow-arctic-900/5">
      <CardHeader>
        <AvatarStack names={members.map((member) => member.name)} />
        <CardTitle className="mt-3 text-xl">Ready to talk with {communityName}?</CardTitle>
        <CardDescription>
          {members.map((member) => `${member.name} (${member.role})`).join(", ")} will talk with
          you. Your teacher only listens and writes a report afterwards.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="space-y-3 text-sm text-muted-foreground">
          <li className="flex items-center gap-3">
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-arctic-50 text-primary">
              <TimerIcon className="size-4" />
            </span>
            The session lasts about {plannedMinutes} minutes and ends by itself.
          </li>
          <li className="flex items-center gap-3">
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-arctic-50 text-primary">
              <MicIcon className="size-4" />
            </span>
            Your browser will ask to use the microphone. Speak whenever you like.
          </li>
          <li className="flex items-center gap-3">
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-arctic-50 text-primary">
              <HeadphonesIcon className="size-4" />
            </span>
            Headphones stop the members from hearing themselves.
          </li>
          <li className="flex items-center gap-3">
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-arctic-50 text-primary">
              <AudioLinesIcon className="size-4" />
            </span>
            Your voice is recorded only to check your pronunciation, and deleted as soon as your
            report is ready.
          </li>
        </ul>
        <div className="mt-4">
          <FormAlert message={error ?? undefined} />
        </div>
      </CardContent>
      <CardFooter>
        <MotionButton size="lg" className="h-10 px-5" onClick={onJoin} disabled={joining}>
          <MicIcon data-icon="inline-start" />
          {joining ? "Joining…" : "Join and unmute"}
        </MotionButton>
      </CardFooter>
    </Card>
  );
}
