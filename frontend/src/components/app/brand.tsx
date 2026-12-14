import { MessagesSquareIcon } from "lucide-react";
import Link from "next/link";

import { cn } from "@/lib/utils";

type BrandProps = {
  href: string;
  className?: string;
  inverted?: boolean;
};

export function Brand({ href, className, inverted = false }: BrandProps) {
  return (
    <Link
      href={href}
      className={cn("flex items-center gap-2 text-lg font-semibold tracking-tight", className)}
    >
      <span
        className={cn(
          "flex size-8 items-center justify-center rounded-lg shadow-sm",
          inverted
            ? "bg-white/15 text-white ring-1 ring-white/30"
            : "bg-linear-to-br from-arctic-500 to-arctic-700 text-white",
        )}
      >
        <MessagesSquareIcon className="size-4" />
      </span>
      <span className={inverted ? "text-white" : "text-arctic-900"}>
        Speak<span className={inverted ? "text-arctic-200" : "text-primary"}>Space</span>
      </span>
    </Link>
  );
}
