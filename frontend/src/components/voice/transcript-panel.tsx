"use client";

import { motion } from "motion/react";
import { useEffect, useRef } from "react";

import { ENTER } from "@/components/motion/presets";
import type { TranscriptLine } from "@/lib/voice-room";
import { cn } from "@/lib/utils";

export function TranscriptPanel({ lines }: { lines: TranscriptLine[] }) {
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [lines.length]);

  return (
    <div
      className="h-80 overflow-y-auto rounded-2xl border bg-card p-4 shadow-sm"
      aria-live="polite"
    >
      {lines.length === 0 ? (
        <p className="text-sm text-muted-foreground">The conversation will appear here.</p>
      ) : (
        <ol className="space-y-3">
          {lines.map((line) => (
            <motion.li
              key={line.id}
              initial={{ opacity: 0, y: 10, x: line.fromLearner ? 12 : -12 }}
              animate={{ opacity: 1, y: 0, x: 0 }}
              transition={ENTER}
              className={cn("text-sm", line.fromLearner && "text-right")}
            >
              <p className="text-xs font-medium text-muted-foreground">{line.speaker}</p>
              <p
                className={cn(
                  "mt-0.5 inline-block max-w-[85%] rounded-2xl px-3.5 py-2 text-left",
                  line.fromLearner
                    ? "rounded-br-md bg-primary text-primary-foreground"
                    : "rounded-bl-md bg-arctic-50 text-foreground ring-1 ring-arctic-100",
                )}
              >
                {line.text}
              </p>
            </motion.li>
          ))}
        </ol>
      )}
      <div ref={bottom} />
    </div>
  );
}
