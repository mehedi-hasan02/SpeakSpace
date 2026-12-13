import type { Metadata } from "next";

import { AuthCard } from "@/components/auth/auth-card";
import { RegisterForm } from "@/components/auth/register-form";

export const metadata: Metadata = { title: "Create account" };

export default function RegisterPage() {
  return (
    <AuthCard
      title="Create your account"
      description="Practise speaking English with your own AI community."
      footerText="Already have an account?"
      footerLink={{ href: "/login", label: "Log in" }}
    >
      <RegisterForm />
    </AuthCard>
  );
}
