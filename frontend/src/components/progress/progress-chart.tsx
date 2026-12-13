"use client";

import { CartesianGrid, Line, LineChart, XAxis, YAxis } from "recharts";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  type ChartConfig,
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart";
import { PROGRESS_SKILLS, type ProgressRow } from "@/lib/progress";

const chartConfig = Object.fromEntries(
  PROGRESS_SKILLS.map((skill, index) => [
    skill.key,
    { label: skill.label, color: `var(--chart-${index + 1})` },
  ]),
) satisfies ChartConfig;

export function ProgressChart({ rows }: { rows: ProgressRow[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Scores over time</CardTitle>
        <CardDescription>Each point is one session. Missing points were not scored.</CardDescription>
      </CardHeader>
      <CardContent>
        <ChartContainer config={chartConfig} className="h-72 w-full">
          <LineChart data={rows} margin={{ left: 0, right: 12, top: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tickMargin={8} />
            <YAxis domain={[0, 100]} tickLine={false} axisLine={false} width={32} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <ChartLegend content={<ChartLegendContent />} />
            {PROGRESS_SKILLS.map((skill) => (
              <Line
                key={skill.key}
                dataKey={skill.key}
                type="monotone"
                stroke={`var(--color-${skill.key})`}
                strokeWidth={skill.key === "overall" ? 3 : 2}
                dot={{ r: 3 }}
                connectNulls
              />
            ))}
          </LineChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}
