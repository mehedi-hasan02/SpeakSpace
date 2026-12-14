"use client";

import { CircleAlertIcon } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";

import { ENTER } from "@/components/motion/presets";
import { Alert, AlertDescription } from "@/components/ui/alert";

export function FormAlert({ message }: { message?: string }) {
  return (
    <AnimatePresence initial={false}>
      {message && (
        <motion.div
          key={message}
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          exit={{ opacity: 0, height: 0 }}
          transition={ENTER}
          className="overflow-hidden"
        >
          <Alert variant="destructive" role="alert">
            <CircleAlertIcon />
            <AlertDescription>{message}</AlertDescription>
          </Alert>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
