import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { ApiError, apiErrorFrom, parseJson } from "@/lib/api/errors";
import { TOKEN_COOKIE } from "@/lib/api/session-cookie";

const API_URL = process.env.API_URL ?? "http://localhost:8001/api/v1";
export const SESSION_EXPIRED_PATH = "/session-expired";

type RequestOptions = {
  method?: string;
  json?: unknown;
  form?: Record<string, string>;
  auth?: boolean;
};

async function currentToken(): Promise<string | undefined> {
  return (await cookies()).get(TOKEN_COOKIE)?.value;
}

function requestBody(options: RequestOptions): { body?: BodyInit; headers: Headers } {
  const headers = new Headers();
  if (options.form) {
    return { body: new URLSearchParams(options.form), headers };
  }
  if (options.json !== undefined) {
    headers.set("Content-Type", "application/json");
    return { body: JSON.stringify(options.json), headers };
  }
  return { headers };
}

export async function backend<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers } = requestBody(options);
  if (options.auth !== false) {
    const token = await currentToken();
    if (!token) {
      redirect(SESSION_EXPIRED_PATH);
    }
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: options.method ?? "GET",
      headers,
      body,
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      "The SpeakSpace server is not reachable. Try again in a moment.",
      503,
      "BACKEND_UNAVAILABLE",
    );
  }

  const data = parseJson(await response.text());
  if (response.status === 401 && options.auth !== false) {
    redirect(SESSION_EXPIRED_PATH);
  }
  if (!response.ok) {
    throw apiErrorFrom(response.status, data);
  }
  return data as T;
}

export async function backendOrNull<T>(path: string): Promise<T | null> {
  try {
    return await backend<T>(path);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return null;
    }
    throw error;
  }
}
