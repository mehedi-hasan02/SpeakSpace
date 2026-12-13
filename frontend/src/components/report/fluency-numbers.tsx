import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { FluencyMetrics } from "@/lib/api/types";
import { fluencyMetrics } from "@/lib/report";

export function FluencyNumbers({ metrics }: { metrics: FluencyMetrics }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>How you spoke</CardTitle>
        <CardDescription>Measured from the timing of your speech, not guessed.</CardDescription>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
          {fluencyMetrics(metrics).map((metric) => (
            <div key={metric.label}>
              <dt className="text-xs text-muted-foreground">{metric.label}</dt>
              <dd className="text-lg font-semibold tabular-nums">{metric.value}</dd>
            </div>
          ))}
        </dl>
      </CardContent>
    </Card>
  );
}
