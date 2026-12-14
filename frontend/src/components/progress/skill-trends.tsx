import { ArrowDownRightIcon, ArrowRightIcon, ArrowUpRightIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader } from "@/components/ui/card";
import type { Progress, Trend } from "@/lib/api/types";
import { formatScore } from "@/lib/format";
import { PROGRESS_SKILLS, TREND_LABELS } from "@/lib/progress";

const TREND_ICONS: Record<Trend, React.ReactNode> = {
  up: <ArrowUpRightIcon />,
  down: <ArrowDownRightIcon />,
  steady: <ArrowRightIcon />,
};

export function SkillTrends({ progress }: { progress: Progress }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
      {PROGRESS_SKILLS.map((skill) => {
        const item = progress.skills[skill.key];
        return (
          <Card key={skill.key} size="sm">
            <CardHeader>
              <CardDescription>{skill.label}</CardDescription>
              <p className="font-heading text-2xl leading-snug font-medium tabular-nums">
                {formatScore(item.latest)}
              </p>
            </CardHeader>
            <CardContent className="space-y-2 text-xs text-muted-foreground">
              <p>Average {item.average === null ? "—" : item.average.toFixed(0)}</p>
              {item.trend ? (
                <Badge variant="secondary" data-trend={item.trend}>
                  {TREND_ICONS[item.trend]}
                  {TREND_LABELS[item.trend]}
                </Badge>
              ) : (
                <p>Trend after two scored sessions</p>
              )}
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
