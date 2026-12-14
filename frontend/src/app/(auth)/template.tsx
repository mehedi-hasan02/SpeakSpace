import type { ReactNode } from "react";

import { FadeIn } from "@/components/motion/fade-in";

export default function AuthTemplate({ children }: { children: ReactNode }) {
  return <FadeIn className="w-full">{children}</FadeIn>;
}
