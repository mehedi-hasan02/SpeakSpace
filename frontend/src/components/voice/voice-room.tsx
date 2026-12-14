"use client";

import { LiveKitRoom, RoomAudioRenderer } from "@livekit/components-react";
import { DisconnectReason } from "livekit-client";
import { useRouter } from "next/navigation";
import { useCallback, useRef, useState, useTransition } from "react";

import { joinSession } from "@/app/(app)/sessions/actions";
import { FormAlert } from "@/components/forms/form-alert";
import { BeforeJoin } from "@/components/voice/before-join";
import { RoomStage } from "@/components/voice/room-stage";
import type { JoinToken, Member } from "@/lib/api/types";

type VoiceRoomProps = {
  sessionId: string;
  communityName: string;
  members: Member[];
  plannedMinutes: number;
};

const MICROPHONE_BLOCKED =
  "SpeakSpace cannot use your microphone. Allow it in the browser's address bar, then reload.";

export function VoiceRoom({ sessionId, communityName, members, plannedMinutes }: VoiceRoomProps) {
  const router = useRouter();
  const [token, setToken] = useState<JoinToken | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [microphoneError, setMicrophoneError] = useState<string | null>(null);
  const [joining, startJoining] = useTransition();
  const leaving = useRef(false);
  const markLeaving = useCallback(() => {
    leaving.current = true;
  }, []);

  function join() {
    startJoining(async () => {
      const result = await joinSession(sessionId);
      if ("error" in result) {
        setError(result.error);
      } else {
        setError(null);
        setToken(result.token);
      }
    });
  }

  function onDisconnected(reason?: DisconnectReason) {
    if (leaving.current || reason === DisconnectReason.CLIENT_INITIATED) {
      return;
    }
    leaving.current = true;
    router.push(`/sessions/${sessionId}/report`);
  }

  if (!token) {
    return (
      <BeforeJoin
        communityName={communityName}
        members={members}
        plannedMinutes={plannedMinutes}
        joining={joining}
        error={error}
        onJoin={join}
      />
    );
  }

  return (
    <LiveKitRoom
      serverUrl={token.url}
      token={token.token}
      connect
      audio
      video={false}
      onDisconnected={onDisconnected}
      onMediaDeviceFailure={() => setMicrophoneError(MICROPHONE_BLOCKED)}
      onError={(failure) => setError(failure.message)}
    >
      <RoomAudioRenderer />
      <div className="space-y-4">
        <FormAlert message={microphoneError ?? error ?? undefined} />
        <RoomStage
          sessionId={sessionId}
          members={members}
          plannedMinutes={plannedMinutes}
          onLeaving={markLeaving}
        />
      </div>
    </LiveKitRoom>
  );
}
