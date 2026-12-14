import { describe, expect, it } from "vitest";

import {
  recordSpeaker,
  secondsLeft,
  sessionFinished,
  speakerAt,
  type SpeakerChange,
  transcriptLines,
} from "@/lib/voice-room";

const HISTORY: SpeakerChange[] = [
  { at: 1_000, name: "Alex" },
  { at: 10_000, name: "Sarah" },
];

describe("speaker history", () => {
  it("records a new speaker and ignores empty names", () => {
    const history = recordSpeaker([], "Alex", 1_000);

    expect(history).toEqual([{ at: 1_000, name: "Alex" }]);
    expect(recordSpeaker(history, "", 2_000)).toBe(history);
  });

  it("does not record the same speaker twice in a moment", () => {
    const history = recordSpeaker([{ at: 1_000, name: "Alex" }], "Alex", 1_400);

    expect(history).toHaveLength(1);
  });

  it("finds who was speaking when a line started, allowing for clock drift", () => {
    expect(speakerAt(HISTORY, 5_000)).toBe("Alex");
    expect(speakerAt(HISTORY, 9_000)).toBe("Sarah");
    expect(speakerAt(HISTORY, 20_000)).toBe("Sarah");
    expect(speakerAt([], 20_000)).toBe("Member");
  });

  it("gives a line that starts before any speaker is known to the first speaker", () => {
    expect(speakerAt([{ at: 9_000, name: "Alex" }], 2_000)).toBe("Alex");
  });
});

describe("transcript lines", () => {
  it("orders lines by time and labels the learner and the members", () => {
    const lines = transcriptLines(
      [
        { id: "b", text: "I work on payments.", identity: "user-1", timestamp: 6_000 },
        { id: "a", text: "Hi Rahim!", identity: "agent-1", timestamp: 2_000 },
        { id: "c", text: "Nice, tell me more.", identity: "agent-1", timestamp: 12_000 },
        { id: "d", text: "   ", identity: "agent-1", timestamp: 13_000 },
      ],
      "user-1",
      HISTORY,
    );

    expect(lines).toEqual([
      { id: "a", speaker: "Alex", text: "Hi Rahim!", fromLearner: false },
      { id: "b", speaker: "You", text: "I work on payments.", fromLearner: true },
      { id: "c", speaker: "Sarah", text: "Nice, tell me more.", fromLearner: false },
    ]);
  });
});

describe("time left", () => {
  it("counts down from the planned minutes and stops at zero", () => {
    expect(secondsLeft(10, 0)).toBe(600);
    expect(secondsLeft(10, 590)).toBe(10);
    expect(secondsLeft(10, 700)).toBe(0);
  });
});

describe("session finished", () => {
  it("is true only when the agent says the session finished", () => {
    expect(sessionFinished({ session_finished: "true" })).toBe(true);
    expect(sessionFinished({ active_speaker_name: "Alex" })).toBe(false);
    expect(sessionFinished({ session_finished: "" })).toBe(false);
  });
});
