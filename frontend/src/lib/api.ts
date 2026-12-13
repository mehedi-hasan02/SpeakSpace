type ErrorBody = {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
};

type FieldError = {
  field: string;
  message: string;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
  ) {
    super(message);
  }
}

function isFieldErrors(details: unknown): details is FieldError[] {
  return Array.isArray(details) && details.length > 0 && "field" in details[0];
}

function errorMessage(body: ErrorBody): string {
  const error = body.error;
  if (isFieldErrors(error?.details)) {
    const first = error.details[0];
    return `${first.field.replaceAll("_", " ")}: ${first.message}`;
  }
  return error?.message ?? "Something went wrong. Please try again.";
}

function parseJson(text: string): unknown {
  try {
    return text ? JSON.parse(text) : null;
  } catch {
    return null;
  }
}

export async function requestJson<T>(
  url: string,
  method: string = "GET",
  body?: unknown,
): Promise<T> {
  const response = await fetch(url, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = parseJson(await response.text());
  if (!response.ok) {
    const errorBody = (data ?? {}) as ErrorBody;
    throw new ApiError(
      errorMessage(errorBody),
      response.status,
      errorBody.error?.code ?? "UNKNOWN",
    );
  }
  return data as T;
}
