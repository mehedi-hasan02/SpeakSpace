"use client";

import { useEffect, useRef } from "react";

import type { TranscriptLine } from "@/lib/voice-room";
import { cn } from "@/lib/utils";

export function TranscriptPanel({ lines }: { lines: TranscriptLine[] }) {
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "nearest" });
  }, [lines.length]);

  return (
    <div className="h-80 overflow-y-auto rounded-xl border bg-background p-4" aria-live="polite">
      {lines.length === 0 ? (
        <p className="text-sm text-muted-foreground">The conversation will appear here.</p>
      ) : (
        <ol className="space-y-3">
          {lines.map((line) => (
            <li key={line.id} className={cn("text-sm", line.fromLearner && "text-right")}>
              <p className="text-xs font-medium text-muted-foreground">{line.speaker}</p>
              <p
                className={cn(
                  "mt-0.5 inline-block rounded-lg px-3 py-2 text-left",
                  line.fromLearner ? "bg-primary text-primary-foreground" : "bg-muted",
                )}
              >
                {line.text}
              </p>
            </li>
          ))}
        </ol>
      )}
      <div ref={bottom} />
    </div>
  );
}
