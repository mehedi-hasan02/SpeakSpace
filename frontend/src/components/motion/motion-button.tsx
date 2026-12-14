"use client";

import { motion } from "motion/react";
import type { ComponentProps } from "react";

import { SPRING } from "@/components/motion/presets";
import { Button } from "@/components/ui/button";

const AnimatedButton = motion.create(Button);

export function MotionButton(props: ComponentProps<typeof AnimatedButton>) {
  return (
    <AnimatedButton whileHover={{ y: -1 }} whileTap={{ scale: 0.97 }} transition={SPRING} {...props} />
  );
}
