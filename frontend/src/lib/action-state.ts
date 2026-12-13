import type { z } from "zod";

import { ApiError } from "@/lib/api/errors";

export type ActionState = {
  error?: string;
  fieldErrors?: Record<string, string>;
  values?: Record<string, string>;
};

export const IDLE: ActionState = {};

export function invalid(error: z.ZodError): ActionState {
  const fieldErrors: Record<string, string> = {};
  for (const issue of error.issues) {
    const field = issue.path.join(".");
    fieldErrors[field] ??= issue.message;
  }
  return { error: "Please check the highlighted fields.", fieldErrors };
}

export function failed(error: unknown): ActionState {
  if (error instanceof ApiError) {
    const hasFieldErrors = Object.keys(error.fieldErrors).length > 0;
    return hasFieldErrors
      ? { error: error.message, fieldErrors: error.fieldErrors }
      : { error: error.message };
  }
  throw error;
}

export function keeping(state: ActionState, values: Record<string, string>): ActionState {
  return { ...state, values };
}
