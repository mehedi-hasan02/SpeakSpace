import { describe, expect, it } from "vitest";

import { loginSchema, registerSchema } from "@/lib/validation/auth";
import { communitySchema, memberSchema } from "@/lib/validation/community";
import { formList, formText } from "@/lib/validation/form-data";

const COMMUNITY = {
  name: "Nimbus Labs",
  description: "",
  community_type: "company",
  topics: ["Cloud", "AI"],
  english_level: "intermediate",
  conversation_style: "professional",
  session_minutes: "10",
};

describe("auth schemas", () => {
  it("accept a normal login and registration", () => {
    expect(loginSchema.safeParse({ email: "a@b.co", password: "x" }).success).toBe(true);
    expect(
      registerSchema.safeParse({ full_name: "Rahim", email: "a@b.co", password: "long-enough" })
        .success,
    ).toBe(true);
  });

  it("reject a short password", () => {
    const result = registerSchema.safeParse({ full_name: "Rahim", email: "a@b.co", password: "123" });
    expect(result.success).toBe(false);
  });
});

describe("community schema", () => {
  it("turns minutes into a number", () => {
    const result = communitySchema.parse(COMMUNITY);
    expect(result.session_minutes).toBe(10);
  });

  it.each(["4", "31", "7.5", "ten"])("rejects %s minutes", (minutes) => {
    expect(communitySchema.safeParse({ ...COMMUNITY, session_minutes: minutes }).success).toBe(
      false,
    );
  });

  it("allows at most ten topics", () => {
    const topics = Array.from({ length: 11 }, (_, index) => `Topic ${index}`);
    expect(communitySchema.safeParse({ ...COMMUNITY, topics }).success).toBe(false);
  });
});

describe("member schema", () => {
  it("needs every field", () => {
    const result = memberSchema.safeParse({
      name: "Alex",
      role: "",
      personality: "Calm",
      speaking_style: "Short",
      voice: "",
    });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues.map((issue) => issue.path[0]).sort()).toEqual(["role", "voice"]);
    }
  });
});

describe("form data", () => {
  it("trims text and splits lists on commas and new lines", () => {
    const form = new FormData();
    form.set("name", "  TechTalk ");
    form.set("topics", "AI, Cloud\n\n testing ,");

    expect(formText(form, "name")).toBe("TechTalk");
    expect(formText(form, "missing")).toBe("");
    expect(formList(form, "topics")).toEqual(["AI", "Cloud", "testing"]);
  });
});
