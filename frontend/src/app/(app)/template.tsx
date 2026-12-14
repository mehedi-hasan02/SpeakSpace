import type { ReactNode } from "react";

import { FadeIn } from "@/components/motion/fade-in";

export default function AppTemplate({ children }: { children: ReactNode }) {
  return <FadeIn>{children}</FadeIn>;
}
