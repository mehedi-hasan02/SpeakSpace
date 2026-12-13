"use client";

import { useActionState } from "react";

import { register } from "@/app/(auth)/actions";
import { FormAlert } from "@/components/forms/form-alert";
import { TextField } from "@/components/forms/text-field";
import { Button } from "@/components/ui/button";
import { FieldGroup } from "@/components/ui/field";
import { IDLE } from "@/lib/action-state";
import { MIN_PASSWORD_LENGTH } from "@/lib/validation/auth";

export function RegisterForm() {
  const [state, formAction, pending] = useActionState(register, IDLE);
  const fieldErrors = state.fieldErrors ?? {};

  return (
    <form action={formAction} noValidate>
      <FieldGroup>
        <TextField
          label="Full name"
          name="full_name"
          autoComplete="name"
          required
          defaultValue={state.values?.full_name}
          error={fieldErrors.full_name}
        />
        <TextField
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          required
          defaultValue={state.values?.email}
          error={fieldErrors.email}
        />
        <TextField
          label="Password"
          name="password"
          type="password"
          autoComplete="new-password"
          required
          description={`At least ${MIN_PASSWORD_LENGTH} characters.`}
          error={fieldErrors.password}
        />
        <FormAlert message={state.error} />
        <Button type="submit" size="lg" disabled={pending}>
          {pending ? "Creating account…" : "Create account"}
        </Button>
      </FieldGroup>
    </form>
  );
}
