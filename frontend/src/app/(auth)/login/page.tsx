import type { Metadata } from "next";

import { AuthCard } from "@/components/auth/auth-card";
import { LoginForm } from "@/components/auth/login-form";

export const metadata: Metadata = { title: "Log in" };

export default function LoginPage() {
  return (
    <AuthCard
      title="Welcome back"
      description="Log in to keep practising your English."
      footerText="New to SpeakSpace?"
      footerLink={{ href: "/register", label: "Create an account" }}
    >
      <LoginForm />
    </AuthCard>
  );
}
