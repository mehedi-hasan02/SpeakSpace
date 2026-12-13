import { backend } from "@/lib/api/server";
import type { User } from "@/lib/api/types";

export async function UserName() {
  const user = await backend<User>("/auth/me");
  return <span className="hidden text-sm text-muted-foreground sm:inline">{user.full_name}</span>;
}
