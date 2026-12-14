import { cn } from "@/lib/utils";

const SHADES = [
  "bg-arctic-100 text-arctic-700",
  "bg-arctic-200 text-arctic-800",
  "bg-arctic-600 text-white",
  "bg-arctic-50 text-arctic-600 ring-1 ring-arctic-200",
];

const SIZES = {
  sm: "size-8 text-xs",
  md: "size-10 text-sm",
  lg: "size-16 text-xl",
};

function shadeFor(name: string): string {
  const total = [...name].reduce((sum, letter) => sum + letter.charCodeAt(0), 0);
  return SHADES[total % SHADES.length];
}

type MemberAvatarProps = {
  name: string;
  size?: keyof typeof SIZES;
  className?: string;
};

export function MemberAvatar({ name, size = "md", className }: MemberAvatarProps) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        "flex shrink-0 items-center justify-center rounded-full font-semibold",
        SIZES[size],
        shadeFor(name),
        className,
      )}
    >
      {name.trim().slice(0, 1).toUpperCase()}
    </span>
  );
}

export function AvatarStack({ names }: { names: string[] }) {
  return (
    <span className="flex -space-x-2">
      {names.map((name) => (
        <MemberAvatar key={name} name={name} size="sm" className="ring-2 ring-card" />
      ))}
    </span>
  );
}
