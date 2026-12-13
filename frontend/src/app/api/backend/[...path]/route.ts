import { cookies } from "next/headers";
import { NextRequest } from "next/server";

import {
  TOKEN_COOKIE,
  callBackend,
  relay,
  serviceUnavailable,
} from "@/lib/server/backend";

async function forward(
  request: NextRequest,
  ctx: RouteContext<"/api/backend/[...path]">,
) {
  const token = (await cookies()).get(TOKEN_COOKIE)?.value;
  if (!token) {
    return Response.json(
      { error: { code: "NOT_LOGGED_IN", message: "Please log in." } },
      { status: 401 },
    );
  }

  const { path } = await ctx.params;
  const target = `/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`;
  const body = await request.text();
  try {
    const response = await callBackend(
      target,
      {
        method: request.method,
        headers: body ? { "Content-Type": "application/json" } : undefined,
        body: body || undefined,
      },
      token,
    );
    const result = await relay(response);
    if (response.status === 401) {
      result.cookies.delete(TOKEN_COOKIE);
    }
    return result;
  } catch {
    return serviceUnavailable();
  }
}

export const GET = forward;
export const POST = forward;
export const PATCH = forward;
export const DELETE = forward;
