"use client";

import { RotateCwIcon } from "lucide-react";
import { useActionState } from "react";

import { retryReport } from "@/app/(app)/sessions/actions";
import { FormAlert } from "@/components/forms/form-alert";
import { SubmitButton } from "@/components/forms/submit-button";
import { IDLE } from "@/lib/action-state";

export function RetryReport({ sessionId }: { sessionId: string }) {
  const [state, formAction, pending] = useActionState(retryReport.bind(null, sessionId), IDLE);
  return (
    <form action={formAction} className="space-y-3">
      <FormAlert message={state.error} />
      <SubmitButton pending={pending} pendingLabel="Trying again…">
        <RotateCwIcon data-icon="inline-start" />
        Try again
      </SubmitButton>
    </form>
  );
}
