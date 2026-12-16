import logging
import uuid
from collections.abc import AsyncIterable, AsyncIterator
from pathlib import Path
from typing import BinaryIO

from livekit import rtc

logger = logging.getLogger(__name__)

RECORDING_SAMPLE_RATE = 16000
BYTES_PER_SAMPLE = 2
MAX_RECORDING_SECONDS = 15 * 60


def recording_path(directory: str, session_id: uuid.UUID) -> Path:
    return Path(directory) / f"{session_id}.pcm"


class LearnerRecording:
    def __init__(self, path: Path, max_seconds: float = MAX_RECORDING_SECONDS) -> None:
        self.path = path
        self.max_bytes = int(max_seconds * RECORDING_SAMPLE_RATE) * BYTES_PER_SAMPLE
        self.written = 0
        self.file: BinaryIO | None = None
        self.resampler: rtc.AudioResampler | None = None
        self.failed = False

    def add(self, frame: rtc.AudioFrame) -> None:
        if self.failed or self.written >= self.max_bytes:
            return
        for resampled in self.to_recording_rate(frame):
            self.write(resampled.data.tobytes())

    def to_recording_rate(self, frame: rtc.AudioFrame) -> list[rtc.AudioFrame]:
        if frame.sample_rate == RECORDING_SAMPLE_RATE:
            return [frame]
        if self.resampler is None:
            self.resampler = rtc.AudioResampler(
                frame.sample_rate, RECORDING_SAMPLE_RATE
            )
        return self.resampler.push(frame)

    def write(self, data: bytes) -> None:
        data = data[: self.max_bytes - self.written]
        try:
            if self.file is None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.file = self.path.open("ab")
            self.file.write(data)
        except OSError as error:
            logger.warning("Learner audio is not recorded: %s", error)
            self.failed = True
            return
        self.written += len(data)

    def close(self) -> None:
        if self.file is not None:
            self.file.close()
            self.file = None


async def recorded(
    frames: AsyncIterable[rtc.AudioFrame], recording: LearnerRecording
) -> AsyncIterator[rtc.AudioFrame]:
    try:
        async for frame in frames:
            recording.add(frame)
            yield frame
    finally:
        recording.close()
