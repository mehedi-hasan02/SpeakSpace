import { describe, expect, it } from "vitest";

import { apiErrorFrom, parseJson } from "@/lib/api/errors";

describe("apiErrorFrom", () => {
  it("keeps the backend message and code", () => {
    const error = apiErrorFrom(409, {
      error: { code: "SESSION_ALREADY_OPEN", message: "Finish your current session first." },
    });

    expect(error.status).toBe(409);
    expect(error.code).toBe("SESSION_ALREADY_OPEN");
    expect(error.message).toBe("Finish your current session first.");
    expect(error.fieldErrors).toEqual({});
  });

  it("turns validation details into one message per field", () => {
    const error = apiErrorFrom(422, {
      error: {
        code: "VALIDATION_ERROR",
        message: "String should have at least 8 characters",
        details: [
          { field: "password", message: "String should have at least 8 characters" },
          { field: "password", message: "A second problem" },
          { field: "email", message: "Not an email" },
        ],
      },
    });

    expect(error.fieldErrors).toEqual({
      password: "String should have at least 8 characters",
      email: "Not an email",
    });
  });

  it("has a friendly fallback for bodies it does not understand", () => {
    const error = apiErrorFrom(502, null);

    expect(error.message).toBe("Something went wrong. Please try again.");
    expect(error.code).toBe("UNKNOWN");
  });
});

describe("parseJson", () => {
  it("returns null for empty or broken bodies", () => {
    expect(parseJson("")).toBeNull();
    expect(parseJson("<html>")).toBeNull();
    expect(parseJson('{"ok":true}')).toEqual({ ok: true });
  });
});
