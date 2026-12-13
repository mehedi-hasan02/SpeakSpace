import { callBackend, logIn, relay, serviceUnavailable } from "@/lib/server/backend";

type RegisterBody = {
  full_name: string;
  email: string;
  password: string;
};

export async function POST(request: Request) {
  const body = (await request.json()) as RegisterBody;
  try {
    const created = await callBackend("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!created.ok) {
      return relay(created);
    }
    return await logIn(body.email, body.password);
  } catch {
    return serviceUnavailable();
  }
}
