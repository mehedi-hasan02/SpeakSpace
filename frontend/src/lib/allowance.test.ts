import { describe, expect, it } from "vitest";

import { allowanceNotice, formatWait } from "@/lib/allowance";

const NOW = new Date("2026-12-14T10:00:00Z");

describe("session allowance", () => {
  it("says how many sessions are left", () => {
    const notice = allowanceNotice({ limit: 3, used: 1, remaining: 2, available_at: null }, NOW);

    expect(notice).toEqual({ summary: "2 of 3 practice sessions left today", blocked: null });
  });

  it("says when the next session opens once the limit is reached", () => {
    const notice = allowanceNotice(
      { limit: 3, used: 3, remaining: 0, available_at: "2026-12-14T15:19:30Z" },
      NOW,
    );

    expect(notice).toEqual({
      summary: null,
      blocked:
        "You have used your 3 practice sessions for the last 24 hours. Your next session opens in 5 h 20 min.",
    });
  });

  it("says nothing when there is no limit", () => {
    const notice = allowanceNotice({ limit: null, used: 7, remaining: null, available_at: null }, NOW);

    expect(notice).toEqual({ summary: null, blocked: null });
  });

  it("rounds waits up to whole minutes", () => {
    expect(formatWait(5)).toBe("1 min");
    expect(formatWait(-30)).toBe("1 min");
    expect(formatWait(59 * 60)).toBe("59 min");
    expect(formatWait(3 * 3600)).toBe("3 h");
  });
});
