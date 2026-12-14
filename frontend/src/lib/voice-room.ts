export const ACTIVE_SPEAKER_ID = "active_speaker_id";
export const ACTIVE_SPEAKER_NAME = "active_speaker_name";
export const AGENT_STATE = "lk.agent.state";
export const SESSION_FINISHED = "session_finished";

export type SpeakerChange = {
  at: number;
  name: string;
};

export type TranscriptSource = {
  id: string;
  text: string;
  identity: string;
  timestamp: number;
};

export type TranscriptLine = {
  id: string;
  speaker: string;
  text: string;
  fromLearner: boolean;
};

const UNKNOWN_MEMBER = "Member";

export function recordSpeaker(history: SpeakerChange[], name: string, at: number): SpeakerChange[] {
  if (!name) {
    return history;
  }
  const last = history[history.length - 1];
  if (last && last.name === name && at - last.at < 1000) {
    return history;
  }
  return [...history, { at, name }];
}

export function speakerAt(history: SpeakerChange[], timestamp: number, slackMs = 1500): string {
  let speaker: string | undefined;
  for (const change of history) {
    if (change.at <= timestamp + slackMs) {
      speaker = change.name;
    }
  }
  return speaker ?? history[0]?.name ?? UNKNOWN_MEMBER;
}

export function transcriptLines(
  sources: TranscriptSource[],
  learnerIdentity: string,
  history: SpeakerChange[],
): TranscriptLine[] {
  return [...sources]
    .filter((source) => source.text.trim())
    .sort((a, b) => a.timestamp - b.timestamp)
    .map((source) => {
      const fromLearner = source.identity === learnerIdentity;
      return {
        id: source.id,
        speaker: fromLearner ? "You" : speakerAt(history, source.timestamp),
        text: source.text.trim(),
        fromLearner,
      };
    });
}

export function secondsLeft(plannedMinutes: number, elapsedSeconds: number): number {
  return Math.max(0, plannedMinutes * 60 - elapsedSeconds);
}

export function sessionFinished(changedAttributes: Record<string, string>): boolean {
  return changedAttributes[SESSION_FINISHED] === "true";
}
