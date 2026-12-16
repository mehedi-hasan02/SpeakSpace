import { describe, expect, it } from "vitest";

import type { Progress, SkillProgress } from "@/lib/api/types";
import { progressRows } from "@/lib/progress";

const EMPTY: SkillProgress = { latest: null, average: null, trend: null, points: [] };

function point(sessionId: string, day: number, score: number) {
  return {
    session_id: sessionId,
    session_started_at: `2026-12-${String(day).padStart(2, "0")}T09:00:00Z`,
    score,
  };
}

describe("progressRows", () => {
  it("puts every skill of one session on one row, oldest first", () => {
    const progress: Progress = {
      sessions_evaluated: 2,
      speaking_minutes: 3,
      skills: {
        overall: { ...EMPTY, points: [point("b", 12, 70), point("a", 10, 60)] },
        grammar: { ...EMPTY, points: [point("a", 10, 55), point("b", 12, 66)] },
        vocabulary: EMPTY,
        coherence: EMPTY,
        fluency: { ...EMPTY, points: [point("b", 12, 80)] },
        pronunciation: { ...EMPTY, points: [point("a", 10, 64)] },
      },
    };

    const rows = progressRows(progress);

    expect(rows.map((row) => row.sessionId)).toEqual(["a", "b"]);
    expect(rows[0]).toMatchObject({ label: "10 Dec", overall: 60, grammar: 55, pronunciation: 64 });
    expect(rows[0].fluency).toBeUndefined();
    expect(rows[1]).toMatchObject({ overall: 70, grammar: 66, fluency: 80 });
  });

  it("is empty without scores", () => {
    const progress: Progress = {
      sessions_evaluated: 0,
      speaking_minutes: 0,
      skills: {
        overall: EMPTY,
        grammar: EMPTY,
        vocabulary: EMPTY,
        coherence: EMPTY,
        fluency: EMPTY,
        pronunciation: EMPTY,
      },
    };

    expect(progressRows(progress)).toEqual([]);
  });
});
