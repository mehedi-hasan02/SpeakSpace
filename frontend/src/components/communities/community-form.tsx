"use client";

import { useActionState } from "react";
import { toast } from "sonner";

import { FormAlert } from "@/components/forms/form-alert";
import { SelectField } from "@/components/forms/select-field";
import { SubmitButton } from "@/components/forms/submit-button";
import { TextField } from "@/components/forms/text-field";
import { FieldGroup } from "@/components/ui/field";
import { type ActionState, IDLE } from "@/lib/action-state";
import type { Community } from "@/lib/api/types";
import {
  COMMUNITY_TYPE_LABELS,
  CONVERSATION_STYLE_LABELS,
  ENGLISH_LEVEL_LABELS,
} from "@/lib/labels";
import {
  MAX_SESSION_MINUTES,
  MAX_TOPICS,
  MIN_SESSION_MINUTES,
} from "@/lib/validation/community";

type CommunityFormAction = (state: ActionState, formData: FormData) => Promise<ActionState>;

type CommunityFormProps = {
  action: CommunityFormAction;
  community?: Community;
  submitLabel: string;
};

function options(labels: Record<string, string>) {
  return Object.entries(labels).map(([value, label]) => ({ value, label }));
}

export function CommunityForm({ action, community, submitLabel }: CommunityFormProps) {
  const [state, formAction, pending] = useActionState(
    async (previous: ActionState, formData: FormData) => {
      const next = await action(previous, formData);
      if (!next.error && community) {
        toast.success("Community saved.");
      }
      return next;
    },
    IDLE,
  );
  const errors = state.fieldErrors ?? {};
  const value = (field: keyof Community, fallback = "") =>
    state.values?.[field] ?? String(community?.[field] ?? fallback);

  return (
    <form action={formAction} noValidate>
      <FieldGroup>
        <TextField label="Name" name="name" required defaultValue={value("name")} error={errors.name} />
        <TextField
          label="Description"
          name="description"
          multiline
          rows={3}
          placeholder="Who is this community and what do they talk about?"
          defaultValue={state.values?.description ?? community?.description ?? ""}
          error={errors.description}
        />
        <div className="grid gap-6 sm:grid-cols-3">
          <SelectField
            label="Type"
            name="community_type"
            options={options(COMMUNITY_TYPE_LABELS)}
            defaultValue={value("community_type", "company")}
            error={errors.community_type}
          />
          <SelectField
            label="English level"
            name="english_level"
            options={options(ENGLISH_LEVEL_LABELS)}
            defaultValue={value("english_level", "intermediate")}
            error={errors.english_level}
          />
          <SelectField
            label="Conversation style"
            name="conversation_style"
            options={options(CONVERSATION_STYLE_LABELS)}
            defaultValue={value("conversation_style", "casual")}
            error={errors.conversation_style}
          />
        </div>
        <TextField
          label="Topics"
          name="topics"
          multiline
          rows={2}
          placeholder="Software architecture, AI, Remote work"
          description={`Separate topics with commas. Up to ${MAX_TOPICS}.`}
          defaultValue={state.values?.topics ?? community?.topics.join(", ") ?? ""}
          error={errors.topics}
        />
        <TextField
          label="Session length (minutes)"
          name="session_minutes"
          type="number"
          min={MIN_SESSION_MINUTES}
          max={MAX_SESSION_MINUTES}
          className="w-32"
          defaultValue={value("session_minutes", "10")}
          error={errors.session_minutes}
        />
        <FormAlert message={state.error} />
        <div>
          <SubmitButton pending={pending} pendingLabel="Saving…">
            {submitLabel}
          </SubmitButton>
        </div>
      </FieldGroup>
    </form>
  );
}
