import { Suspense } from "react";

import { logout } from "@/app/(auth)/actions";
import { Brand } from "@/components/app/brand";
import { NavLinks, NavLinksFallback } from "@/components/app/nav-links";
import { UserName } from "@/components/app/user-name";
import { Button } from "@/components/ui/button";

export function AppHeader() {
  return (
    <header className="sticky top-0 z-40 border-b bg-card/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-8 px-6">
        <Brand href="/dashboard" />
        <Suspense fallback={<NavLinksFallback />}>
          <NavLinks />
        </Suspense>
        <div className="ml-auto flex items-center gap-3">
          <Suspense>
            <UserName />
          </Suspense>
          <form action={logout}>
            <Button type="submit" variant="outline">
              Log out
            </Button>
          </form>
        </div>
      </div>
    </header>
  );
}
