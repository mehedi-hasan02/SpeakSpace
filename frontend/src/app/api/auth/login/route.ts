import { logIn, serviceUnavailable } from "@/lib/server/backend";

type LoginBody = {
  email: string;
  password: string;
};

export async function POST(request: Request) {
  const { email, password } = (await request.json()) as LoginBody;
  try {
    return await logIn(email, password);
  } catch {
    return serviceUnavailable();
  }
}
