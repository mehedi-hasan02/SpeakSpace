import { backend } from "@/lib/api/server";
import type { User } from "@/lib/api/types";

export async function UserName() {
  const user = await backend<User>("/auth/me");
  return (
    <span className="hidden items-center gap-2 text-sm text-muted-foreground sm:flex">
      <span className="flex size-8 items-center justify-center rounded-full bg-arctic-100 font-semibold text-arctic-700">
        {user.full_name.trim().slice(0, 1).toUpperCase()}
      </span>
      {user.full_name}
    </span>
  );
}
