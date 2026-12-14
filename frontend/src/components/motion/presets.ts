import type { Transition, Variants } from "motion/react";

export const EASE_OUT: Transition["ease"] = [0.22, 1, 0.36, 1];

export const ENTER: Transition = { duration: 0.4, ease: EASE_OUT };

export const SPRING: Transition = { type: "spring", stiffness: 380, damping: 30 };

export const RISE: Variants = {
  hidden: { opacity: 0, y: 14 },
  shown: { opacity: 1, y: 0, transition: ENTER },
};
