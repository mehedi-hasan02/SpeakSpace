import type { Progress, Scores, Trend } from "@/lib/api/types";
import { formatShortDate } from "@/lib/format";

export type ScoreKey = keyof Scores;

export const PROGRESS_SKILLS: { key: ScoreKey; label: string }[] = [
  { key: "overall", label: "Overall" },
  { key: "grammar", label: "Grammar" },
  { key: "vocabulary", label: "Vocabulary" },
  { key: "coherence", label: "Coherence" },
  { key: "fluency", label: "Fluency" },
  { key: "pronunciation", label: "Pronunciation" },
];

export type ProgressRow = {
  sessionId: string;
  startedAt: string;
  label: string;
} & Partial<Record<ScoreKey, number>>;

export function progressRows(progress: Progress): ProgressRow[] {
  const rows = new Map<string, ProgressRow>();
  for (const { key } of PROGRESS_SKILLS) {
    for (const point of progress.skills[key].points) {
      const row = rows.get(point.session_id) ?? {
        sessionId: point.session_id,
        startedAt: point.session_started_at,
        label: formatShortDate(point.session_started_at),
      };
      row[key] = point.score;
      rows.set(point.session_id, row);
    }
  }
  return [...rows.values()].sort((a, b) => a.startedAt.localeCompare(b.startedAt));
}

export const TREND_LABELS: Record<Trend, string> = {
  up: "Improving",
  down: "Slipping",
  steady: "Steady",
};
