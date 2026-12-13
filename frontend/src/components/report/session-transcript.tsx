import { Card, CardContent } from "@/components/ui/card";
import type { Message } from "@/lib/api/types";
import { formatClock } from "@/lib/format";
import { cn } from "@/lib/utils";

export function SessionTranscript({ messages }: { messages: Message[] }) {
  if (messages.length === 0) {
    return <p className="text-sm text-muted-foreground">Nothing was said in this session.</p>;
  }
  return (
    <Card>
      <CardContent>
        <ol className="space-y-3">
          {messages.map((message) => (
            <li key={message.id} className="grid grid-cols-[3.5rem_6rem_1fr] gap-3 text-sm">
              <span className="tabular-nums text-muted-foreground">
                {formatClock(message.start_ms / 1000)}
              </span>
              <span
                className={cn(
                  "font-medium",
                  message.speaker === "user" ? "text-primary" : "text-foreground",
                )}
              >
                {message.speaker === "user" ? "You" : message.speaker_name}
              </span>
              <span>
                {message.text}
                {message.interrupted && (
                  <span className="ml-1 text-xs text-muted-foreground">(cut off)</span>
                )}
              </span>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}
