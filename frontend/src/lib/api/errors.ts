type FieldError = {
  field: string;
  message: string;
};

type ErrorBody = {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function isFieldErrorList(details: unknown): details is FieldError[] {
  return (
    Array.isArray(details) &&
    details.every((item) => typeof item === "object" && item !== null && "field" in item)
  );
}

export function apiErrorFrom(status: number, body: unknown): ApiError {
  const error = (body as ErrorBody | null)?.error;
  const fieldErrors: Record<string, string> = {};
  if (isFieldErrorList(error?.details)) {
    for (const item of error.details) {
      fieldErrors[item.field] ??= item.message;
    }
  }
  return new ApiError(
    error?.message ?? "Something went wrong. Please try again.",
    status,
    error?.code ?? "UNKNOWN",
    fieldErrors,
  );
}

export function parseJson(text: string): unknown {
  try {
    return text ? JSON.parse(text) : null;
  } catch {
    return null;
  }
}
