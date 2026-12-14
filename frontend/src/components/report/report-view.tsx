import { Stagger, StaggerItem } from "@/components/motion/stagger";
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
      <TabsContent value="feedback" className="pt-4">
        <Stagger className="space-y-6" gap={0.1}>
          {!hasScores(report) && (
            <StaggerItem>
              <Alert>
                <AlertTitle>Not enough speech to score</AlertTitle>
                <AlertDescription>
                  Scores need at least a few answers of your own. Talk a little longer next time and
                  your teacher will score every skill.
                </AlertDescription>
              </Alert>
            </StaggerItem>
          )}
          {report.summary && (
            <StaggerItem>
              <p className="text-lg">{report.summary}</p>
            </StaggerItem>
          )}
          <StaggerItem>
            <ScoreOverview report={report} />
          </StaggerItem>
          <StaggerItem>
            <NextSteps strengths={report.strengths} nextSteps={report.next_steps} />
          </StaggerItem>
          <StaggerItem>
            <SkillFeedback report={report} />
          </StaggerItem>
          {report.metrics && (
            <StaggerItem>
              <FluencyNumbers metrics={report.metrics} />
            </StaggerItem>
          )}
        </Stagger>
      </TabsContent>
      <TabsContent value="transcript" className="pt-4">
        <SessionTranscript messages={messages} />
      </TabsContent>
    </Tabs>
  );
}
