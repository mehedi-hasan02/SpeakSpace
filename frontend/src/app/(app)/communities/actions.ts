"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { type ActionState, failed, invalid, keeping } from "@/lib/action-state";
import { backend } from "@/lib/api/server";
import type { Community } from "@/lib/api/types";
import { communitySchema, memberSchema } from "@/lib/validation/community";
import { formList, formText } from "@/lib/validation/form-data";

const COMMUNITY_FIELDS = [
  "name",
  "description",
  "community_type",
  "english_level",
  "conversation_style",
  "session_minutes",
  "topics",
] as const;
const MEMBER_FIELDS = ["name", "role", "personality", "speaking_style", "voice"] as const;

function textValues(formData: FormData, fields: readonly string[]): Record<string, string> {
  return Object.fromEntries(fields.map((field) => [field, formText(formData, field)]));
}

function communityInput(formData: FormData) {
  const values = textValues(formData, COMMUNITY_FIELDS);
  const parsed = communitySchema.safeParse({ ...values, topics: formList(formData, "topics") });
  return { values, parsed };
}

function withoutEmptyDescription<T extends { description: string }>(input: T) {
  return { ...input, description: input.description || null };
}

export async function createFromTemplate(
  _state: ActionState,
  formData: FormData,
): Promise<ActionState> {
  let community: Community;
  try {
    community = await backend<Community>("/communities/from-template", {
      method: "POST",
      json: { template_key: formText(formData, "template_key") },
    });
  } catch (error) {
    return failed(error);
  }
  redirect(`/communities/${community.id}`);
}

export async function createCommunity(
  _state: ActionState,
  formData: FormData,
): Promise<ActionState> {
  const { values, parsed } = communityInput(formData);
  if (!parsed.success) {
    return keeping(invalid(parsed.error), values);
  }
  let community: Community;
  try {
    community = await backend<Community>("/communities", {
      method: "POST",
      json: withoutEmptyDescription(parsed.data),
    });
  } catch (error) {
    return keeping(failed(error), values);
  }
  redirect(`/communities/${community.id}`);
}

export async function updateCommunity(
  communityId: string,
  _state: ActionState,
  formData: FormData,
): Promise<ActionState> {
  const { values, parsed } = communityInput(formData);
  if (!parsed.success) {
    return keeping(invalid(parsed.error), values);
  }
  try {
    await backend(`/communities/${communityId}`, {
      method: "PATCH",
      json: withoutEmptyDescription(parsed.data),
    });
  } catch (error) {
    return keeping(failed(error), values);
  }
  refresh();
  return { values };
}

export async function deleteCommunity(communityId: string): Promise<void> {
  await backend(`/communities/${communityId}`, { method: "DELETE" });
  redirect("/communities");
}

export async function addMember(
  communityId: string,
  _state: ActionState,
  formData: FormData,
): Promise<ActionState> {
  const values = textValues(formData, MEMBER_FIELDS);
  const parsed = memberSchema.safeParse(values);
  if (!parsed.success) {
    return keeping(invalid(parsed.error), values);
  }
  try {
    await backend(`/communities/${communityId}/members`, { method: "POST", json: parsed.data });
  } catch (error) {
    return keeping(failed(error), values);
  }
  refresh();
  return {};
}

export async function updateMember(
  memberId: string,
  _state: ActionState,
  formData: FormData,
): Promise<ActionState> {
  const values = textValues(formData, MEMBER_FIELDS);
  const parsed = memberSchema.safeParse(values);
  if (!parsed.success) {
    return keeping(invalid(parsed.error), values);
  }
  try {
    await backend(`/members/${memberId}`, { method: "PATCH", json: parsed.data });
  } catch (error) {
    return keeping(failed(error), values);
  }
  refresh();
  return { values };
}

export async function deleteMember(memberId: string): Promise<void> {
  await backend(`/members/${memberId}`, { method: "DELETE" });
  refresh();
}
