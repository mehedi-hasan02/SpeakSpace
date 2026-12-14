import { ScoreBar, ScoreRing } from "@/components/report/animated-score";
import { Card, CardContent, CardDescription, CardHeader } from "@/components/ui/card";
import type { Report } from "@/lib/api/types";
import { formatScore } from "@/lib/format";
import { SKILLS, scoreBand } from "@/lib/report";

export function ScoreOverview({ report }: { report: Report }) {
  return (
    <div className="grid gap-4 md:grid-cols-[minmax(0,15rem)_1fr]">
      <Card className="justify-center bg-linear-to-b from-card to-arctic-50 text-center">
        <CardHeader className="gap-3">
          <CardDescription>Overall</CardDescription>
          <ScoreRing score={report.scores.overall} testId="overall-score" />
          <CardDescription className="font-medium text-arctic-700">
            {scoreBand(report.scores.overall)}
          </CardDescription>
        </CardHeader>
      </Card>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {SKILLS.map((skill, index) => {
          const score = report.scores[skill.name];
          return (
            <Card key={skill.name} size="sm">
              <CardHeader>
                <CardDescription>{skill.label}</CardDescription>
                <p className="mt-2 text-4xl font-semibold tabular-nums">{formatScore(score)}</p>
              </CardHeader>
              <CardContent className="mt-auto space-y-2">
                <ScoreBar score={score} delay={0.2 + index * 0.1} />
                <p className="text-xs text-muted-foreground">{scoreBand(score)}</p>
              </CardContent>
            </Card>
          );
        })}
        <Card size="sm">
          <CardHeader>
            <CardDescription>Pronunciation</CardDescription>
            <p className="mt-2 text-4xl font-semibold">—</p>
          </CardHeader>
          <CardContent className="mt-auto">
            <p className="text-xs text-muted-foreground">{report.pronunciation.reason}</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
