import { describe, expect, it } from "vitest";

import { SAMPLE_RATE, silence, wavFromPcm } from "@/e2e/learner-audio";

describe("learner audio", () => {
  it("makes silence of the right length", () => {
    expect(silence(1.5).length).toBe(SAMPLE_RATE * 1.5 * 2);
  });

  it("wraps raw pcm in a 16-bit mono wav header", () => {
    const wav = wavFromPcm(Buffer.alloc(480));

    expect(wav.toString("ascii", 0, 4)).toBe("RIFF");
    expect(wav.toString("ascii", 8, 12)).toBe("WAVE");
    expect(wav.readUInt32LE(4)).toBe(36 + 480);
    expect(wav.readUInt16LE(22)).toBe(1);
    expect(wav.readUInt32LE(24)).toBe(SAMPLE_RATE);
    expect(wav.readUInt16LE(34)).toBe(16);
    expect(wav.readUInt32LE(40)).toBe(480);
    expect(wav.length).toBe(44 + 480);
  });
});
