import { describe, expect, it } from "vitest";

import { failed, invalid, keeping } from "@/lib/action-state";
import { ApiError } from "@/lib/api/errors";
import { registerSchema } from "@/lib/validation/auth";

describe("action state", () => {
  it("shows one message per invalid field", () => {
    const parsed = registerSchema.safeParse({ full_name: "", email: "nope", password: "short" });
    if (parsed.success) {
      throw new Error("expected invalid input");
    }

    const state = invalid(parsed.error);

    expect(state.error).toBe("Please check the highlighted fields.");
    expect(Object.keys(state.fieldErrors ?? {}).sort()).toEqual(["email", "full_name", "password"]);
  });

  it("passes backend errors on, with field errors only when there are some", () => {
    expect(failed(new ApiError("Invalid email or password.", 401, "INVALID_CREDENTIALS"))).toEqual({
      error: "Invalid email or password.",
    });
    expect(failed(new ApiError("Taken", 409, "NAME_TAKEN", { name: "Taken" }))).toEqual({
      error: "Taken",
      fieldErrors: { name: "Taken" },
    });
  });

  it("rethrows errors that are not from the backend", () => {
    expect(() => failed(new TypeError("bug"))).toThrow(TypeError);
  });

  it("keeps the typed values", () => {
    expect(keeping({ error: "x" }, { email: "a@b.co" })).toEqual({
      error: "x",
      values: { email: "a@b.co" },
    });
  });
});
