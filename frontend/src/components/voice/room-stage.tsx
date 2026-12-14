"use client";

import {
  useIsSpeaking,
  useLocalParticipant,
  useParticipantAttributes,
  useRemoteParticipants,
  useRoomContext,
  useTrackToggle,
  useTranscriptions,
} from "@livekit/components-react";
import { MicIcon, MicOffIcon, PhoneOffIcon } from "lucide-react";
import { type Participant, RoomEvent, Track } from "livekit-client";
import { useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

import { endSession } from "@/app/(app)/sessions/actions";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { ParticipantTile } from "@/components/voice/participant-tile";
import { TranscriptPanel } from "@/components/voice/transcript-panel";
import type { Member } from "@/lib/api/types";
import { formatClock } from "@/lib/format";
import {
  ACTIVE_SPEAKER_ID,
  ACTIVE_SPEAKER_NAME,
  AGENT_STATE,
  recordSpeaker,
  secondsLeft,
  sessionFinished,
  type SpeakerChange,
  transcriptLines,
} from "@/lib/voice-room";

type RoomStageProps = {
  sessionId: string;
  members: Member[];
  plannedMinutes: number;
  onLeaving: () => void;
};

function useElapsedSeconds(): number {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setElapsed((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  return elapsed;
}

function useSpeakerHistory(): SpeakerChange[] {
  const room = useRoomContext();
  const [history, setHistory] = useState<SpeakerChange[]>([]);
  useEffect(() => {
    const onChange = (changed: Record<string, string>, participant: Participant) => {
      if (participant.isAgent && ACTIVE_SPEAKER_NAME in changed) {
        setHistory((current) => recordSpeaker(current, changed[ACTIVE_SPEAKER_NAME], Date.now()));
      }
    };
    room.on(RoomEvent.ParticipantAttributesChanged, onChange);
    return () => {
      room.off(RoomEvent.ParticipantAttributesChanged, onChange);
    };
  }, [room]);
  return history;
}

function useLeaveWhenFinished(sessionId: string, onLeaving: () => void) {
  const room = useRoomContext();
  const router = useRouter();
  useEffect(() => {
    const onChange = (changed: Record<string, string>, participant: Participant) => {
      if (participant.isAgent && sessionFinished(changed)) {
        onLeaving();
        void room.disconnect().finally(() => router.push(`/sessions/${sessionId}/report`));
      }
    };
    room.on(RoomEvent.ParticipantAttributesChanged, onChange);
    return () => {
      room.off(RoomEvent.ParticipantAttributesChanged, onChange);
    };
  }, [room, router, sessionId, onLeaving]);
}

function statusText(
  agentPresent: boolean,
  activeName: string,
  agentState: string,
  learnerSpeaking: boolean,
  waitingFor: string,
): string {
  if (!agentPresent) {
    return `Waiting for ${waitingFor} to join…`;
  }
  if (activeName) {
    return `${activeName} is speaking`;
  }
  if (learnerSpeaking) {
    return "You are speaking";
  }
  if (agentState === "thinking") {
    return "Thinking of a reply…";
  }
  return "Listening";
}

function EndSessionButton({ sessionId, onLeaving }: { sessionId: string; onLeaving: () => void }) {
  const room = useRoomContext();
  const [ending, startEnding] = useTransition();

  function end() {
    onLeaving();
    startEnding(async () => {
      await room.disconnect();
      await endSession(sessionId);
    });
  }

  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button variant="destructive" size="lg">
          <PhoneOffIcon data-icon="inline-start" />
          End session
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>End the session now?</AlertDialogTitle>
          <AlertDialogDescription>
            Your report is written from what you said so far.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={ending}>Keep talking</AlertDialogCancel>
          <Button variant="destructive" onClick={end} disabled={ending}>
            {ending ? "Ending…" : "End session"}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

function MicrophoneButton() {
  const { enabled, pending, toggle } = useTrackToggle({ source: Track.Source.Microphone });
  return (
    <Button variant="outline" size="lg" onClick={() => toggle()} disabled={pending}>
      {enabled ? <MicIcon data-icon="inline-start" /> : <MicOffIcon data-icon="inline-start" />}
      {enabled ? "Mute" : "Unmute"}
    </Button>
  );
}

export function RoomStage({ sessionId, members, plannedMinutes, onLeaving }: RoomStageProps) {
  const agent = useRemoteParticipants().find((participant) => participant.isAgent);
  const { attributes = {} } = useParticipantAttributes({ participant: agent });
  const { localParticipant } = useLocalParticipant();
  const learnerSpeaking = useIsSpeaking(localParticipant);
  const transcriptions = useTranscriptions();
  const history = useSpeakerHistory();
  const elapsed = useElapsedSeconds();
  useLeaveWhenFinished(sessionId, onLeaving);

  const activeId = attributes[ACTIVE_SPEAKER_ID] ?? "";
  const activeName = attributes[ACTIVE_SPEAKER_NAME] ?? "";
  const lines = transcriptLines(
    transcriptions.map((item) => ({
      id: item.streamInfo.id,
      text: item.text,
      identity: item.participantInfo.identity,
      timestamp: item.streamInfo.timestamp,
    })),
    localParticipant.identity,
    history,
  );
  const status = statusText(
    Boolean(agent),
    activeName,
    attributes[AGENT_STATE] ?? "",
    learnerSpeaking,
    members.map((member) => member.name).join(" and "),
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm font-medium" role="status" data-testid="room-status">
          {status}
        </p>
        <p className="text-sm tabular-nums text-muted-foreground">
          {formatClock(elapsed)} · {formatClock(secondsLeft(plannedMinutes, elapsed))} left
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {members.map((member) => (
          <ParticipantTile
            key={member.id}
            name={member.name}
            detail={member.role}
            speaking={activeId === member.id}
          />
        ))}
        <ParticipantTile name="You" detail="Learner" speaking={learnerSpeaking} learner />
      </div>
      <TranscriptPanel lines={lines} />
      <div className="flex flex-wrap justify-center gap-3">
        <MicrophoneButton />
        <EndSessionButton sessionId={sessionId} onLeaving={onLeaving} />
      </div>
    </div>
  );
}
