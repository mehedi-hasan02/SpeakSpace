import { ArrowRightIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { Report } from "@/lib/api/types";
import { formatScore } from "@/lib/format";
import { SKILLS } from "@/lib/report";

export function SkillFeedback({ report }: { report: Report }) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {SKILLS.map((skill) => {
        const feedback = report.skills[skill.name];
        if (!feedback) {
          return null;
        }
        return (
          <Card key={skill.name}>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                {skill.label}
                <Badge variant="secondary" className="tabular-nums">
                  {formatScore(feedback.score)} / 100
                </Badge>
              </CardTitle>
              <CardDescription>{skill.hint}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              <p>{feedback.summary}</p>
              {feedback.examples.length > 0 && (
                <ul className="space-y-3">
                  {feedback.examples.map((example) => (
                    <li key={example.quote} className="rounded-lg border bg-muted/40 p-3">
                      <p className="flex flex-wrap items-center gap-2">
                        <span className="text-muted-foreground line-through decoration-red-400">
                          {example.quote}
                        </span>
                        <ArrowRightIcon className="size-3.5 text-muted-foreground" />
                        <span className="font-medium">{example.suggestion}</span>
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">{example.issue}</p>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
