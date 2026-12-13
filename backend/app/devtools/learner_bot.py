import argparse
import asyncio
import time
from dataclasses import dataclass
from typing import Any

import httpx
from livekit import rtc

from app.core.config import get_settings
from app.devtools.voice_test import (
    API_URL,
    DEFAULT_PASSWORD,
    REPORT_COMMAND,
    end_open_sessions,
    sign_in,
    techtalk_community_id,
)
from app.integrations.kokoro.tts import SAMPLE_RATE, SPEECH_PATH
from app.realtime.conversation import ACTIVE_SPEAKER_ID, ACTIVE_SPEAKER_NAME

BOT_EMAIL = "learner-bot@example.com"
BOT_VOICE = "bm_george"
FRAME_SAMPLES = SAMPLE_RATE // 100
FRAME_BYTES = FRAME_SAMPLES * 2
SILENCE = bytes(FRAME_BYTES)
REPLY_AFTER_SECONDS = 1.5
EXTRA_SECONDS = 120
POLL_SECONDS = 0.1

LEARNER_LINES = (
    "Hi everyone, I am Rahim. I work as a backend developer in a small company.",
    "Yes, I has been working with Python and Postgres for about three years.",
    "Right now we are building a payment service, and the hardest part is testing.",
    "I think we should write more tests, but my team don't have enough time.",
    "Last month we had a big outage because one service was not handle the errors.",
    "After that we added better alerts, and now we see problems much faster.",
    "For me, code review is very useful because I learn a lot from my colleagues.",
    "I agree with you. Small pull requests are more easy to review.",
    "In the future I want to learn more about system design and cloud architecture.",
    "Sometimes I feel nervous when I speak English in meetings, but practice helps.",
    "That is a good question. I think the user experience is the most important.",
    "Thank you, this conversation was really helpful for me.",
)


@dataclass
class TurnWatcher:
    member_speaking: bool = False
    member_stopped_at: float | None = None
    answered: bool = True

    def speaker_changed(self, speaker_id: str, now: float) -> None:
        if speaker_id:
            self.member_speaking = True
            self.answered = False
        else:
            self.member_speaking = False
            self.member_stopped_at = now

    def should_reply(self, now: float, wait: float = REPLY_AFTER_SECONDS) -> bool:
        return (
            not self.member_speaking
            and not self.answered
            and self.member_stopped_at is not None
            and now - self.member_stopped_at >= wait
        )

    def replied(self) -> None:
        self.answered = True


def learner_line(index: int) -> str:
    return LEARNER_LINES[index % len(LEARNER_LINES)]


def next_frame(buffer: bytearray) -> bytes:
    if not buffer:
        return SILENCE
    frame = bytes(buffer[:FRAME_BYTES]).ljust(FRAME_BYTES, b"\0")
    del buffer[:FRAME_BYTES]
    return frame


class Microphone:
    def __init__(self) -> None:
        self.source = rtc.AudioSource(SAMPLE_RATE, 1, queue_size_ms=200)
        self.buffer = bytearray()

    def say(self, pcm: bytes) -> None:
        self.buffer.extend(pcm)

    async def run(self) -> None:
        while True:
            frame = next_frame(self.buffer)
            await self.source.capture_frame(
                rtc.AudioFrame(frame, SAMPLE_RATE, 1, FRAME_SAMPLES)
            )


def start_bot_session(minutes: int) -> tuple[str, str]:
    with httpx.Client(base_url=API_URL, timeout=15) as api:
        headers = sign_in(api, BOT_EMAIL, DEFAULT_PASSWORD)
        community_id = techtalk_community_id(api, headers)
        api.patch(
            f"/communities/{community_id}",
            headers=headers,
            json={"session_minutes": minutes},
        ).raise_for_status()
        end_open_sessions(api, headers)
        session = api.post(
            "/sessions", headers=headers, json={"community_id": community_id}
        )
        session.raise_for_status()
        session_id = str(session.json()["id"])
        join = api.post(f"/sessions/{session_id}/join", headers=headers)
        join.raise_for_status()
        return session_id, str(join.json()["token"])


def session_status(session_id: str) -> str:
    with httpx.Client(base_url=API_URL, timeout=15) as api:
        headers = sign_in(api, BOT_EMAIL, DEFAULT_PASSWORD)
        response = api.get(f"/sessions/{session_id}", headers=headers)
        return str(response.json()["status"])


async def synthesize(kokoro: httpx.AsyncClient, text: str) -> bytes:
    body = {"input": text, "voice": BOT_VOICE, "response_format": "pcm"}
    response = await kokoro.post(SPEECH_PATH, json=body)
    response.raise_for_status()
    return response.content


async def talk(minutes: int) -> None:
    settings = get_settings()
    session_id, token = start_bot_session(minutes)
    print(f"Session {session_id}: {minutes} minutes, learner voice {BOT_VOICE}")

    started = time.monotonic()
    watcher = TurnWatcher()
    room_closed = asyncio.Event()

    def clock() -> str:
        return f"{time.monotonic() - started:6.1f}s"

    def on_attributes(changed: dict[str, str], participant: Any) -> None:
        if ACTIVE_SPEAKER_ID not in changed:
            return
        watcher.speaker_changed(changed[ACTIVE_SPEAKER_ID], time.monotonic())
        name = changed.get(ACTIVE_SPEAKER_NAME, "")
        print(f"{clock()} {name or 'member'} {'speaks' if name else 'stopped'}")

    room = rtc.Room()
    room.on("participant_attributes_changed", on_attributes)
    room.on("disconnected", lambda reason: room_closed.set())
    await room.connect(settings.LIVEKIT_URL, token)

    microphone = Microphone()
    track = rtc.LocalAudioTrack.create_audio_track(
        "learner-microphone", microphone.source
    )
    await room.local_participant.publish_track(
        track, rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
    )
    microphone_task = asyncio.create_task(microphone.run())

    deadline = started + minutes * 60 + EXTRA_SECONDS
    lines_said = 0
    async with httpx.AsyncClient(base_url=settings.KOKORO_URL, timeout=30) as kokoro:
        while not room_closed.is_set() and time.monotonic() < deadline:
            if watcher.should_reply(time.monotonic()):
                watcher.replied()
                text = learner_line(lines_said)
                microphone.say(await synthesize(kokoro, text))
                lines_said += 1
                print(f"{clock()} learner: {text}")
            await asyncio.sleep(POLL_SECONDS)

    microphone_task.cancel()
    ended_by_agent = room_closed.is_set()
    await room.disconnect()
    await asyncio.sleep(2)
    print(f"\nLearner lines said: {lines_said}")
    print(
        f"Room closed by the agent: {'yes' if ended_by_agent else 'no (time ran out)'}"
    )
    print(f"Session status: {session_status(session_id)}")
    print(f"Report: docker compose exec api {REPORT_COMMAND} {session_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scripted learner for voice tests")
    parser.add_argument("--minutes", type=int, default=5, choices=range(5, 31))
    args = parser.parse_args()
    asyncio.run(talk(args.minutes))


if __name__ == "__main__":
    main()
