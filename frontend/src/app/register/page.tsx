import type { Metadata } from "next";
import Link from "next/link";

import { AuthCard } from "@/components/AuthCard";
import { RegisterForm } from "@/components/RegisterForm";

export const metadata: Metadata = { title: "Create account · SpeakSpace" };

export default function RegisterPage() {
  return (
    <AuthCard
      title="Create your account"
      subtitle="Practise speaking English with your own AI community."
      footer={
        <>
          Already have an account?{" "}
          <Link href="/login" className="font-medium text-indigo-600 hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <RegisterForm />
    </AuthCard>
  );
}
