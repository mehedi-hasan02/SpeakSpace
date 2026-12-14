"use client";

import { animate, motion, useMotionValue, useReducedMotion, useTransform } from "motion/react";
import { useEffect, useId } from "react";

import { EASE_OUT } from "@/components/motion/presets";
import { cn } from "@/lib/utils";

const FILL_SECONDS = 1.2;
const RING_SIZE = 148;
const RING_STROKE = 12;
const RING_RADIUS = (RING_SIZE - RING_STROKE) / 2;

export function CountUp({ value, testId }: { value: number; testId?: string }) {
  const reduceMotion = useReducedMotion();
  const count = useMotionValue(reduceMotion ? value : 0);
  const shown = useTransform(count, (current) => Math.round(current));

  useEffect(() => {
    const controls = animate(count, value, {
      duration: reduceMotion ? 0 : FILL_SECONDS,
      ease: EASE_OUT,
    });
    return () => controls.stop();
  }, [count, value, reduceMotion]);

  return <motion.span data-testid={testId}>{shown}</motion.span>;
}

export function ScoreRing({ score, testId }: { score: number | null; testId?: string }) {
  const gradientId = useId();
  return (
    <div className="relative mx-auto" style={{ width: RING_SIZE, height: RING_SIZE }}>
      <svg width={RING_SIZE} height={RING_SIZE} className="-rotate-90" aria-hidden="true">
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="var(--color-arctic-400)" />
            <stop offset="100%" stopColor="var(--color-arctic-700)" />
          </linearGradient>
        </defs>
        <circle
          cx={RING_SIZE / 2}
          cy={RING_SIZE / 2}
          r={RING_RADIUS}
          fill="none"
          stroke="var(--color-arctic-50)"
          strokeWidth={RING_STROKE}
        />
        {score !== null && (
          <motion.circle
            cx={RING_SIZE / 2}
            cy={RING_SIZE / 2}
            r={RING_RADIUS}
            fill="none"
            stroke={`url(#${gradientId})`}
            strokeWidth={RING_STROKE}
            strokeLinecap="round"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: score / 100 }}
            transition={{ duration: FILL_SECONDS, ease: EASE_OUT }}
          />
        )}
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-5xl font-semibold tabular-nums">
        {score === null ? (
          <span data-testid={testId}>—</span>
        ) : (
          <CountUp value={score} testId={testId} />
        )}
      </span>
    </div>
  );
}

export function ScoreBar({ score, delay = 0 }: { score: number | null; delay?: number }) {
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-arctic-50">
      <motion.div
        className={cn(
          "h-full rounded-full bg-linear-to-r from-arctic-400 to-arctic-600",
          score === null && "hidden",
        )}
        initial={{ width: 0 }}
        animate={{ width: `${score ?? 0}%` }}
        transition={{ duration: 0.9, ease: EASE_OUT, delay }}
      />
    </div>
  );
}
