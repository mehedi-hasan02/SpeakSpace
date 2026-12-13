"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { type ActionState, failed, invalid, keeping } from "@/lib/action-state";
import { ApiError } from "@/lib/api/errors";
import { backend } from "@/lib/api/server";
import { TOKEN_COOKIE, tokenCookieOptions } from "@/lib/api/session-cookie";
import { loginSchema, registerSchema } from "@/lib/validation/auth";
import { formText } from "@/lib/validation/form-data";

type TokenResponse = {
  access_token: string;
  expires_in: number;
};

async function signIn(email: string, password: string): Promise<void> {
  const token = await backend<TokenResponse>("/auth/login", {
    method: "POST",
    form: { username: email, password },
    auth: false,
  });
  (await cookies()).set(TOKEN_COOKIE, token.access_token, tokenCookieOptions(token.expires_in));
}

export async function login(_state: ActionState, formData: FormData): Promise<ActionState> {
  const values = { email: formText(formData, "email") };
  const parsed = loginSchema.safeParse({ ...values, password: formData.get("password") });
  if (!parsed.success) {
    return keeping(invalid(parsed.error), values);
  }
  try {
    await signIn(parsed.data.email, parsed.data.password);
  } catch (error) {
    return keeping(failed(error), values);
  }
  redirect("/dashboard");
}

export async function register(_state: ActionState, formData: FormData): Promise<ActionState> {
  const values = {
    full_name: formText(formData, "full_name"),
    email: formText(formData, "email"),
  };
  const parsed = registerSchema.safeParse({ ...values, password: formData.get("password") });
  if (!parsed.success) {
    return keeping(invalid(parsed.error), values);
  }
  try {
    await backend("/auth/register", { method: "POST", json: parsed.data, auth: false });
    await signIn(parsed.data.email, parsed.data.password);
  } catch (error) {
    return keeping(failed(error), values);
  }
  redirect("/dashboard");
}

export async function logout(): Promise<void> {
  try {
    await backend("/auth/logout", { method: "POST" });
  } catch (error) {
    if (!(error instanceof ApiError)) {
      throw error;
    }
  }
  (await cookies()).delete(TOKEN_COOKIE);
  redirect("/login");
}
