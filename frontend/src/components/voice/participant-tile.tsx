"use client";

import { AnimatePresence, motion } from "motion/react";

import { MemberAvatar } from "@/components/app/member-avatar";
import { ENTER, SPRING } from "@/components/motion/presets";
import { cn } from "@/lib/utils";

type ParticipantTileProps = {
  name: string;
  detail: string;
  speaking: boolean;
  learner?: boolean;
};

const BAR_HEIGHTS = [
  ["30%", "100%", "45%"],
  ["70%", "35%", "90%"],
  ["45%", "85%", "30%"],
];

function SpeakingRings() {
  return (
    <>
      {[0, 0.6].map((delay) => (
        <motion.span
          key={delay}
          className="absolute inset-0 rounded-full bg-arctic-400"
          initial={{ scale: 1, opacity: 0.45 }}
          animate={{ scale: 1.7, opacity: 0 }}
          transition={{ duration: 1.4, repeat: Infinity, ease: "easeOut", delay }}
        />
      ))}
    </>
  );
}

function SpeakingBars() {
  return (
    <span className="flex h-4 items-end gap-0.5" aria-hidden="true">
      {BAR_HEIGHTS.map((heights, index) => (
        <motion.span
          key={index}
          className="w-1 rounded-full bg-primary"
          animate={{ height: heights }}
          transition={{
            duration: 0.9,
            repeat: Infinity,
            repeatType: "mirror",
            delay: index * 0.12,
          }}
        />
      ))}
    </span>
  );
}

export function ParticipantTile({ name, detail, speaking, learner = false }: ParticipantTileProps) {
  return (
    <motion.div
      data-speaking={speaking}
      animate={{ scale: speaking ? 1.03 : 1, y: speaking ? -2 : 0 }}
      transition={SPRING}
      className={cn(
        "flex flex-col items-center gap-3 rounded-2xl border bg-card p-6 text-center shadow-sm transition-colors",
        speaking && "border-arctic-300 bg-arctic-50 shadow-lg shadow-arctic-600/10",
      )}
    >
      <div className="relative">
        <AnimatePresence>{speaking && <SpeakingRings />}</AnimatePresence>
        <MemberAvatar
          name={name}
          size="lg"
          className={cn("relative", learner && "bg-arctic-600 text-white ring-0")}
        />
      </div>
      <div>
        <p className="font-medium">{name}</p>
        <p className="text-xs text-muted-foreground">{detail}</p>
      </div>
      <div className="flex h-4 items-center" aria-live="polite">
        <AnimatePresence mode="wait">
          {speaking && (
            <motion.span
              key="speaking"
              className="flex items-center gap-2 text-xs font-medium text-primary"
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={ENTER}
            >
              <SpeakingBars />
              Speaking
            </motion.span>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
}
