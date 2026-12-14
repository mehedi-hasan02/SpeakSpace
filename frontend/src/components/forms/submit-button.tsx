import type { ComponentProps } from "react";

import { MotionButton } from "@/components/motion/motion-button";

type SubmitButtonProps = ComponentProps<typeof MotionButton> & {
  pending: boolean;
  pendingLabel: string;
};

export function SubmitButton({ pending, pendingLabel, children, ...button }: SubmitButtonProps) {
  return (
    <MotionButton type="submit" disabled={pending} {...button}>
      {pending ? pendingLabel : children}
    </MotionButton>
  );
}
