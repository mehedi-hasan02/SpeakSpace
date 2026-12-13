"use client";

import { useActionState } from "react";

import { FormAlert } from "@/components/forms/form-alert";
import { SelectField } from "@/components/forms/select-field";
import { SubmitButton } from "@/components/forms/submit-button";
import { TextField } from "@/components/forms/text-field";
import { FieldGroup } from "@/components/ui/field";
import { type ActionState, IDLE } from "@/lib/action-state";
import type { Member } from "@/lib/api/types";
import type { VoiceOption } from "@/lib/voices";

type MemberFormAction = (state: ActionState, formData: FormData) => Promise<ActionState>;

type MemberFormProps = {
  action: MemberFormAction;
  voices: VoiceOption[];
  member?: Member;
  submitLabel: string;
  onSaved?: () => void;
};

export function MemberForm({ action, voices, member, submitLabel, onSaved }: MemberFormProps) {
  const [state, formAction, pending] = useActionState(
    async (previous: ActionState, formData: FormData) => {
      const next = await action(previous, formData);
      if (!next.error) {
        onSaved?.();
      }
      return next;
    },
    IDLE,
  );
  const errors = state.fieldErrors ?? {};
  const value = (field: keyof Member) =>
    state.values?.[field] ?? (member ? String(member[field] ?? "") : "");

  return (
    <form action={formAction} noValidate>
      <FieldGroup>
        <div className="grid gap-6 sm:grid-cols-2">
          <TextField label="Name" name="name" required defaultValue={value("name")} error={errors.name} />
          <TextField
            label="Role"
            name="role"
            required
            placeholder="Product Manager"
            defaultValue={value("role")}
            error={errors.role}
          />
        </div>
        <TextField
          label="Personality"
          name="personality"
          multiline
          rows={2}
          placeholder="Curious and encouraging. Loves talking about users."
          defaultValue={value("personality")}
          error={errors.personality}
        />
        <TextField
          label="Speaking style"
          name="speaking_style"
          placeholder="Warm, asks follow-up questions."
          defaultValue={value("speaking_style")}
          error={errors.speaking_style}
        />
        <SelectField
          label="Voice"
          name="voice"
          options={voices}
          placeholder="Choose a voice"
          defaultValue={value("voice") || undefined}
          error={errors.voice}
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
