import { describe, expect, it } from "vitest";

import { capitalize, formatClock, formatDateTime, formatScore } from "@/lib/format";

describe("format", () => {
  it("shows a dash for missing values", () => {
    expect(formatScore(null)).toBe("—");
    expect(formatScore(undefined)).toBe("—");
    expect(formatScore(0)).toBe("0");
    expect(formatDateTime(null)).toBe("—");
  });

  it("formats dates the same way on server and browser", () => {
    expect(formatDateTime("2026-12-13T07:09:15Z")).toBe("13 Dec 2026, 07:09");
  });

  it("shows a session clock", () => {
    expect(formatClock(0)).toBe("0:00");
    expect(formatClock(65.9)).toBe("1:05");
    expect(formatClock(-3)).toBe("0:00");
  });

  it("capitalizes labels", () => {
    expect(capitalize("intermediate")).toBe("Intermediate");
    expect(capitalize("")).toBe("");
  });
});
