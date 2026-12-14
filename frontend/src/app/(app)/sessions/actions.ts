"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { type ActionState, failed, IDLE } from "@/lib/action-state";
import { ApiError } from "@/lib/api/errors";
import { backend } from "@/lib/api/server";
import type { JoinToken, PracticeSession } from "@/lib/api/types";
import { formText } from "@/lib/validation/form-data";

export type JoinResult = { token: JoinToken } | { error: string };

export async function startSession(_state: ActionState, formData: FormData): Promise<ActionState> {
  const communityId = formText(formData, "community_id");
  if (!communityId) {
    return { error: "Choose a community first." };
  }
  let session: PracticeSession;
  try {
    session = await backend<PracticeSession>("/sessions", {
      method: "POST",
      json: { community_id: communityId },
    });
  } catch (error) {
    return failed(error);
  }
  redirect(`/sessions/${session.id}`);
}

export async function joinSession(sessionId: string): Promise<JoinResult> {
  try {
    const token = await backend<JoinToken>(`/sessions/${sessionId}/join`, { method: "POST" });
    return { token };
  } catch (error) {
    if (error instanceof ApiError) {
      return { error: error.message };
    }
    throw error;
  }
}

export async function endSession(sessionId: string): Promise<void> {
  await backend(`/sessions/${sessionId}/end`, { method: "POST" });
  redirect(`/sessions/${sessionId}/report`);
}

export async function retryReport(sessionId: string): Promise<ActionState> {
  try {
    await backend(`/sessions/${sessionId}/report/retry`, { method: "POST" });
  } catch (error) {
    return failed(error);
  }
  refresh();
  return IDLE;
}
