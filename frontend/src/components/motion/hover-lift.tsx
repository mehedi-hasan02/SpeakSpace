"use client";

import { motion } from "motion/react";
import type { ReactNode } from "react";

import { SPRING } from "@/components/motion/presets";

export function HoverLift({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div
      className={className}
      whileHover={{ y: -4, boxShadow: "0 16px 32px -16px rgb(15 37 55 / 0.28)" }}
      transition={SPRING}
      style={{ borderRadius: "var(--radius-xl)" }}
    >
      {children}
    </motion.div>
  );
}
