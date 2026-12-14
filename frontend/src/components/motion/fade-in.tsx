"use client";

import { motion } from "motion/react";
import type { ReactNode } from "react";

import { ENTER } from "@/components/motion/presets";

type FadeInProps = {
  children: ReactNode;
  className?: string;
  delay?: number;
};

export function FadeIn({ children, className, delay = 0 }: FadeInProps) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ ...ENTER, delay }}
    >
      {children}
    </motion.div>
  );
}
