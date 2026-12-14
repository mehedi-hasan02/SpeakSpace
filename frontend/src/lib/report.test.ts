import { describe, expect, it } from "vitest";

import type { FluencyMetrics, Report } from "@/lib/api/types";
import { fluencyMetrics, hasScores, scoreBand } from "@/lib/report";

const METRICS: FluencyMetrics = {
  learner_turns: 13,
  learner_words: 160,
  speaking_seconds: 57.4,
  words_per_minute: 167.3,
  mean_words_per_turn: 12.3,
  short_turn_share: 0,
  median_reply_delay_seconds: 2.7,
  learner_talk_share: 0.33,
  filler_count: 0,
  fillers_per_100_words: 0,
  lexical_diversity: 0.93,
};

describe("report helpers", () => {
  it("turns fluency metrics into readable numbers", () => {
    const values = Object.fromEntries(fluencyMetrics(METRICS).map((item) => [item.label, item.value]));

    expect(values["Speaking time"]).toBe("57 s");
    expect(values["Words per minute"]).toBe("167");
    expect(values["Words per turn"]).toBe("12.3");
    expect(values["Time before answering"]).toBe("2.7 s");
    expect(values["Your share of talk time"]).toBe("33%");
    expect(values["Word variety"]).toBe("93%");
  });

  it("does not show filler words, because speech-to-text removes them", () => {
    const labels = fluencyMetrics({ ...METRICS, filler_count: 5 }).map((item) => item.label);

    expect(labels.some((label) => /filler/i.test(label))).toBe(false);
  });

  it("shows dashes for metrics that could not be measured", () => {
    const values = fluencyMetrics({
      ...METRICS,
      words_per_minute: null,
      median_reply_delay_seconds: null,
      lexical_diversity: null,
    }).map((item) => item.value);

    expect(values.filter((value) => value === "—")).toHaveLength(3);
  });

  it("knows when a report has no scores at all", () => {
    const empty = {
      scores: { overall: null, grammar: null, vocabulary: null, coherence: null, fluency: null },
    } as Report;

    expect(hasScores(empty)).toBe(false);
    expect(hasScores({ ...empty, scores: { ...empty.scores, fluency: 70 } })).toBe(true);
  });

  it.each([
    [95, "Excellent"],
    [75, "Good"],
    [60, "Fair"],
    [59, "Needs work"],
    [null, "Not scored"],
  ])("names score %s as %s", (score, band) => {
    expect(scoreBand(score)).toBe(band);
  });
});
