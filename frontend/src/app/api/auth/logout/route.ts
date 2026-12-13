import { cookies } from "next/headers";

import { TOKEN_COOKIE, callBackend, loggedOut } from "@/lib/server/backend";

export async function POST() {
  const token = (await cookies()).get(TOKEN_COOKIE)?.value;
  if (token) {
    await callBackend("/auth/logout", { method: "POST" }, token).catch(() => null);
  }
  return loggedOut();
}
