import asyncio
import logging
from collections import deque
from collections.abc import AsyncIterable, AsyncIterator

from livekit import rtc
from livekit.agents import vad

logger = logging.getLogger(__name__)

PREROLL_SECONDS = 0.5
TAIL_SECONDS = 1.0
KEEPALIVE_SECONDS = 20.0


def silent_like(frame: rtc.AudioFrame) -> rtc.AudioFrame:
    return rtc.AudioFrame.create(
        sample_rate=frame.sample_rate,
        num_channels=frame.num_channels,
        samples_per_channel=frame.samples_per_channel,
    )


class SpeechGate:
    def __init__(
        self,
        voice_detector: vad.VAD,
        preroll_seconds: float = PREROLL_SECONDS,
        tail_seconds: float = TAIL_SECONDS,
        keepalive_seconds: float = KEEPALIVE_SECONDS,
    ) -> None:
        self.voice_detector = voice_detector
        self.preroll_seconds = preroll_seconds
        self.tail_seconds = tail_seconds
        self.keepalive_seconds = keepalive_seconds
        self.speaking = False
        self.tail_left = 0.0
        self.unsent_seconds = 0.0
        self.held: deque[rtc.AudioFrame] = deque()
        self.held_seconds = 0.0
        self.heard_seconds = 0.0
        self.sent_seconds = 0.0

    def on_speech_start(self) -> None:
        self.speaking = True

    def on_speech_end(self) -> None:
        self.speaking = False
        self.tail_left = self.tail_seconds

    def pass_frame(self, frame: rtc.AudioFrame) -> list[rtc.AudioFrame]:
        self.heard_seconds += frame.duration
        if self.speaking:
            frames = [*self.held, frame]
            self.held.clear()
            self.held_seconds = 0.0
        elif self.tail_left > 0:
            self.tail_left -= frame.duration
            frames = [frame]
        else:
            self.hold(frame)
            self.unsent_seconds += frame.duration
            keepalive_due = self.unsent_seconds >= self.keepalive_seconds
            frames = [silent_like(frame)] if keepalive_due else []
        if frames:
            self.unsent_seconds = 0.0
        self.sent_seconds += sum(sent.duration for sent in frames)
        return frames

    def hold(self, frame: rtc.AudioFrame) -> None:
        self.held.append(frame)
        self.held_seconds += frame.duration
        while (
            self.held
            and self.held_seconds - self.held[0].duration >= self.preroll_seconds
        ):
            self.held_seconds -= self.held.popleft().duration

    async def follow(self, stream: vad.VADStream) -> None:
        async for event in stream:
            if event.type == vad.VADEventType.START_OF_SPEECH:
                self.on_speech_start()
            elif event.type == vad.VADEventType.END_OF_SPEECH:
                self.on_speech_end()

    async def filter(
        self, audio: AsyncIterable[rtc.AudioFrame]
    ) -> AsyncIterator[rtc.AudioFrame]:
        stream = self.voice_detector.stream()
        follower = asyncio.create_task(self.follow(stream))
        try:
            async for frame in audio:
                stream.push_frame(frame)
                for passed in self.pass_frame(frame):
                    yield passed
        finally:
            follower.cancel()
            await asyncio.gather(follower, return_exceptions=True)
            await stream.aclose()
            logger.info(
                "Speech-to-text got %.0f of %.0f seconds of learner audio",
                self.sent_seconds,
                self.heard_seconds,
            )
