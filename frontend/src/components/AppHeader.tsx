"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Button } from "@/components/Button";
import { requestJson } from "@/lib/api";
import type { User } from "@/lib/types";
import { useBackend } from "@/lib/useBackend";

export function AppHeader() {
  const router = useRouter();
  const backend = useBackend();
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    backend<User>("/auth/me").then(setUser, () => null);
  }, [backend]);

  async function logOut() {
    await requestJson("/api/auth/logout", "POST").catch(() => null);
    router.replace("/login");
  }

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
        <Link href="/dashboard" className="text-lg font-semibold text-indigo-600">
          SpeakSpace
        </Link>
        <div className="flex items-center gap-4">
          {user && <span className="text-sm text-slate-600">{user.full_name}</span>}
          <Button variant="secondary" onClick={logOut}>
            Log out
          </Button>
        </div>
      </div>
    </header>
  );
}
