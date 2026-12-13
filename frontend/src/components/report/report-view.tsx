import { FluencyNumbers } from "@/components/report/fluency-numbers";
import { NextSteps } from "@/components/report/next-steps";
import { ScoreOverview } from "@/components/report/score-overview";
import { SessionTranscript } from "@/components/report/session-transcript";
import { SkillFeedback } from "@/components/report/skill-feedback";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { Message, Report } from "@/lib/api/types";
import { hasScores } from "@/lib/report";

export function ReportView({ report, messages }: { report: Report; messages: Message[] }) {
  return (
    <Tabs defaultValue="feedback">
      <TabsList>
        <TabsTrigger value="feedback">Feedback</TabsTrigger>
        <TabsTrigger value="transcript">Transcript</TabsTrigger>
      </TabsList>
      <TabsContent value="feedback" className="space-y-6 pt-4">
        {!hasScores(report) && (
          <Alert>
            <AlertTitle>Not enough speech to score</AlertTitle>
            <AlertDescription>
              Scores need at least a few answers of your own. Talk a little longer next time and
              your teacher will score every skill.
            </AlertDescription>
          </Alert>
        )}
        {report.summary && <p className="text-lg">{report.summary}</p>}
        <ScoreOverview report={report} />
        <NextSteps strengths={report.strengths} nextSteps={report.next_steps} />
        <SkillFeedback report={report} />
        {report.metrics && <FluencyNumbers metrics={report.metrics} />}
      </TabsContent>
      <TabsContent value="transcript" className="pt-4">
        <SessionTranscript messages={messages} />
      </TabsContent>
    </Tabs>
  );
}
