import { NextResponse } from "next/server";

export const TOKEN_COOKIE = "speakspace_token";

const API_URL = process.env.API_URL ?? "http://localhost:8001/api/v1";

type TokenResponse = {
  access_token: string;
  expires_in: number;
};

export function backendUrl(path: string): string {
  return `${API_URL}${path}`;
}

export function callBackend(
  path: string,
  init: RequestInit = {},
  token?: string,
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  return fetch(backendUrl(path), { ...init, headers, cache: "no-store" });
}

export async function relay(response: Response): Promise<NextResponse> {
  const body = await response.text();
  return new NextResponse(body || null, {
    status: response.status,
    headers: {
      "Content-Type": response.headers.get("Content-Type") ?? "application/json",
    },
  });
}

export function serviceUnavailable(): NextResponse {
  return NextResponse.json(
    {
      error: {
        code: "BACKEND_UNAVAILABLE",
        message: "The SpeakSpace server is not reachable. Try again in a moment.",
      },
    },
    { status: 503 },
  );
}

export async function logIn(email: string, password: string): Promise<NextResponse> {
  const response = await callBackend("/auth/login", {
    method: "POST",
    body: new URLSearchParams({ username: email, password }),
  });
  if (!response.ok) {
    return relay(response);
  }
  const token = (await response.json()) as TokenResponse;
  const result = NextResponse.json({ ok: true });
  result.cookies.set(TOKEN_COOKIE, token.access_token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: token.expires_in,
  });
  return result;
}

export function loggedOut(): NextResponse {
  const result = NextResponse.json({ ok: true });
  result.cookies.delete(TOKEN_COOKIE);
  return result;
}
