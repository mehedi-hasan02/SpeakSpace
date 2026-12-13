"use client";

import { useActionState } from "react";

import { createFromTemplate } from "@/app/(app)/communities/actions";
import { FormAlert } from "@/components/forms/form-alert";
import { SubmitButton } from "@/components/forms/submit-button";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { IDLE } from "@/lib/action-state";
import type { CommunityTemplate } from "@/lib/api/types";
import { ENGLISH_LEVEL_LABELS } from "@/lib/labels";

function TemplateCard({ template }: { template: CommunityTemplate }) {
  const [state, formAction, pending] = useActionState(createFromTemplate, IDLE);
  return (
    <Card className="flex flex-col">
      <CardHeader>
        <CardTitle>{template.name}</CardTitle>
        <CardDescription>{template.description}</CardDescription>
      </CardHeader>
      <CardContent className="flex-1 space-y-3 text-sm">
        <div className="flex flex-wrap gap-2">
          <Badge variant="secondary">{ENGLISH_LEVEL_LABELS[template.english_level]}</Badge>
          <Badge variant="secondary">{template.session_minutes} minutes</Badge>
        </div>
        <ul className="space-y-1 text-muted-foreground">
          {template.members.map((member) => (
            <li key={member.name}>
              <span className="font-medium text-foreground">{member.name}</span>, {member.role}
            </li>
          ))}
        </ul>
        <FormAlert message={state.error} />
      </CardContent>
      <CardFooter>
        <form action={formAction}>
          <input type="hidden" name="template_key" value={template.key} />
          <SubmitButton pending={pending} pendingLabel="Creating…">
            Use {template.name}
          </SubmitButton>
        </form>
      </CardFooter>
    </Card>
  );
}

export function TemplatePicker({ templates }: { templates: CommunityTemplate[] }) {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {templates.map((template) => (
        <TemplateCard key={template.key} template={template} />
      ))}
    </div>
  );
}
