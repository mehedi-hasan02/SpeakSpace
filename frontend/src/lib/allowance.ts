import type { SessionAllowance } from "@/lib/api/types";

export type AllowanceNotice = {
  summary: string | null;
  blocked: string | null;
};

export function formatWait(seconds: number): string {
  const totalMinutes = Math.max(1, Math.ceil(seconds / 60));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours && minutes) {
    return `${hours} h ${minutes} min`;
  }
  return hours ? `${hours} h` : `${minutes} min`;
}

export function allowanceNotice(allowance: SessionAllowance, now: Date): AllowanceNotice {
  const { limit, remaining, available_at: availableAt } = allowance;
  if (limit === null || remaining === null) {
    return { summary: null, blocked: null };
  }
  if (availableAt !== null) {
    const seconds = (new Date(availableAt).getTime() - now.getTime()) / 1000;
    return {
      summary: null,
      blocked: `You have used your ${limit} practice sessions for the last 24 hours. Your next session opens in ${formatWait(seconds)}.`,
    };
  }
  return { summary: `${remaining} of ${limit} practice sessions left today`, blocked: null };
}
