import type { ComponentProps } from "react";

import { Field, FieldDescription, FieldError, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

type TextFieldProps = {
  label: string;
  name: string;
  error?: string;
  description?: string;
  multiline?: boolean;
} & Omit<ComponentProps<"input"> & ComponentProps<"textarea">, "name">;

export function TextField({
  label,
  name,
  error,
  description,
  multiline = false,
  ...input
}: TextFieldProps) {
  const Control = multiline ? Textarea : Input;
  return (
    <Field data-invalid={Boolean(error)}>
      <FieldLabel htmlFor={name}>{label}</FieldLabel>
      <Control id={name} name={name} aria-invalid={Boolean(error)} {...input} />
      {description && <FieldDescription>{description}</FieldDescription>}
      {error && <FieldError>{error}</FieldError>}
    </Field>
  );
}
