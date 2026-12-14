"use client";

import { motion } from "motion/react";
import type { ReactNode } from "react";

import { RISE } from "@/components/motion/presets";

type StaggerProps = {
  children: ReactNode;
  className?: string;
  gap?: number;
};

export function Stagger({ children, className, gap = 0.07 }: StaggerProps) {
  return (
    <motion.div
      className={className}
      initial="hidden"
      animate="shown"
      variants={{ hidden: {}, shown: { transition: { staggerChildren: gap } } }}
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div className={className} variants={RISE}>
      {children}
    </motion.div>
  );
}
