import { cn } from "@/lib/utils";

type ParticipantTileProps = {
  name: string;
  detail: string;
  speaking: boolean;
  learner?: boolean;
};

export function ParticipantTile({ name, detail, speaking, learner = false }: ParticipantTileProps) {
  return (
    <div
      data-speaking={speaking}
      className={cn(
        "flex flex-col items-center gap-3 rounded-xl border bg-background p-6 text-center transition-shadow",
        speaking && "border-primary shadow-[0_0_0_3px] shadow-primary/20",
      )}
    >
      <div
        className={cn(
          "flex size-16 items-center justify-center rounded-full text-xl font-semibold",
          learner ? "bg-primary text-primary-foreground" : "bg-muted",
        )}
      >
        {name.slice(0, 1).toUpperCase()}
      </div>
      <div>
        <p className="font-medium">{name}</p>
        <p className="text-xs text-muted-foreground">{detail}</p>
      </div>
      <p
        className={cn("h-4 text-xs font-medium text-primary", !speaking && "invisible")}
        aria-live="polite"
      >
        Speaking
      </p>
    </div>
  );
}
