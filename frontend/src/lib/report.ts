import type { FluencyMetrics, Report, SkillName } from "@/lib/api/types";

export const SKILLS: { name: SkillName; label: string; hint: string }[] = [
  { name: "grammar", label: "Grammar", hint: "Accuracy of tenses, agreement and word order" },
  { name: "vocabulary", label: "Vocabulary", hint: "Range and precision of your words" },
  { name: "coherence", label: "Coherence", hint: "Answering the question and linking ideas" },
  {
    name: "fluency",
    label: "Fluency",
    hint: "Measured from your speed, turns, reply time, filler sounds and English use",
  },
  {
    name: "pronunciation",
    label: "Pronunciation",
    hint: "Checked from a recording of your voice: how easy you are to understand",
  },
];

export type Metric = {
  label: string;
  value: string;
};

function numberOrDash(value: number | null, digits = 0, unit = ""): string {
  return value === null ? "—" : `${value.toFixed(digits)}${unit}`;
}

function percentOrDash(value: number | null): string {
  return value === null ? "—" : `${Math.round(value * 100)}%`;
}

export function fluencyMetrics(metrics: FluencyMetrics): Metric[] {
  return [
    { label: "Speaking time", value: `${Math.round(metrics.speaking_seconds)} s` },
    { label: "Your turns", value: String(metrics.learner_turns) },
    { label: "Words per minute", value: numberOrDash(metrics.words_per_minute) },
    { label: "Words per turn", value: numberOrDash(metrics.mean_words_per_turn, 1) },
    { label: "Time before answering", value: numberOrDash(metrics.median_reply_delay_seconds, 1, " s") },
    { label: "Your share of talk time", value: percentOrDash(metrics.learner_talk_share) },
    { label: "Word variety", value: percentOrDash(metrics.lexical_diversity) },
    { label: "Filler sounds", value: String(metrics.filler_count) },
    { label: "Spoken in English", value: percentOrDash(metrics.english_share) },
  ];
}

export function hasScores(report: Report): boolean {
  return Object.values(report.scores).some((score) => score !== null);
}

export function scoreBand(score: number | null): string {
  if (score === null) {
    return "Not scored";
  }
  if (score >= 90) {
    return "Excellent";
  }
  if (score >= 75) {
    return "Good";
  }
  if (score >= 60) {
    return "Fair";
  }
  return "Needs work";
}
