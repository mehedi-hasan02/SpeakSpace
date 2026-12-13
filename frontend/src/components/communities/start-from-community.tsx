"use client";

import { useActionState } from "react";
import { toast } from "sonner";

import { startSession } from "@/app/(app)/sessions/actions";
import { SubmitButton } from "@/components/forms/submit-button";
import { type ActionState, IDLE } from "@/lib/action-state";
import type { Community } from "@/lib/api/types";
import { MIN_MEMBERS } from "@/lib/validation/community";

export function StartFromCommunity({ community }: { community: Community }) {
  const [, formAction, pending] = useActionState(
    async (previous: ActionState, formData: FormData) => {
      const next = await startSession(previous, formData);
      if (next.error) {
        toast.error(next.error);
      }
      return next;
    },
    IDLE,
  );
  return (
    <form action={formAction}>
      <input type="hidden" name="community_id" value={community.id} />
      <SubmitButton
        pending={pending}
        pendingLabel="Starting…"
        disabled={pending || community.members.length < MIN_MEMBERS}
      >
        Start a session
      </SubmitButton>
    </form>
  );
}
