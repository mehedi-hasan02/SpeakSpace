import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { Report } from "@/lib/api/types";
import { formatScore } from "@/lib/format";
import { SKILLS, scoreBand } from "@/lib/report";
import { cn } from "@/lib/utils";

function ScoreBar({ score }: { score: number | null }) {
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
      <div
        className={cn("h-full rounded-full bg-primary", score === null && "hidden")}
        style={{ width: `${score ?? 0}%` }}
      />
    </div>
  );
}

export function ScoreOverview({ report }: { report: Report }) {
  return (
    <div className="grid gap-4 md:grid-cols-[minmax(0,14rem)_1fr]">
      <Card className="justify-center text-center">
        <CardHeader>
          <CardDescription>Overall</CardDescription>
          <CardTitle className="text-5xl tabular-nums" data-testid="overall-score">
            {formatScore(report.scores.overall)}
          </CardTitle>
          <CardDescription>{scoreBand(report.scores.overall)}</CardDescription>
        </CardHeader>
      </Card>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {SKILLS.map((skill) => {
          const score = report.scores[skill.name];
          return (
            <Card key={skill.name} size="sm">
              <CardHeader>
                <CardDescription>{skill.label}</CardDescription>
                <CardTitle className="text-2xl tabular-nums">{formatScore(score)}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                <ScoreBar score={score} />
                <p className="text-xs text-muted-foreground">{scoreBand(score)}</p>
              </CardContent>
            </Card>
          );
        })}
        <Card size="sm">
          <CardHeader>
            <CardDescription>Pronunciation</CardDescription>
            <CardTitle className="text-2xl">—</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground">{report.pronunciation.reason}</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
