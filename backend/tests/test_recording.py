import uuid
from collections.abc import AsyncIterator
from pathlib import Path

from livekit import rtc

from app.realtime.recording import (
    RECORDING_SAMPLE_RATE,
    LearnerRecording,
    recorded,
    recording_path,
)


def frame(
    sample_rate: int = RECORDING_SAMPLE_RATE, value: int = 1000
) -> rtc.AudioFrame:
    samples = sample_rate // 100
    audio = rtc.AudioFrame.create(sample_rate, 1, samples)
    data = audio.data
    for index in range(samples):
        data[index] = value
    return audio


async def stream(frames: list[rtc.AudioFrame]) -> AsyncIterator[rtc.AudioFrame]:
    for item in frames:
        yield item


def test_recording_path_is_named_after_the_session() -> None:
    session_id = uuid.uuid4()

    assert recording_path("/recordings", session_id) == Path(
        f"/recordings/{session_id}.pcm"
    )


async def test_frames_pass_through_and_are_written(tmp_path: Path) -> None:
    path = tmp_path / "audio" / "session.pcm"
    frames = [frame(), frame()]

    passed = [item async for item in recorded(stream(frames), LearnerRecording(path))]

    assert passed == frames
    assert path.read_bytes() == b"".join(item.data.tobytes() for item in frames)


async def test_higher_sample_rate_is_resampled(tmp_path: Path) -> None:
    path = tmp_path / "session.pcm"
    frames = [frame(sample_rate=24000) for _ in range(50)]

    [item async for item in recorded(stream(frames), LearnerRecording(path))]

    seconds = path.stat().st_size / 2 / RECORDING_SAMPLE_RATE
    assert 0.4 < seconds <= 0.5


async def test_recording_stops_at_its_limit(tmp_path: Path) -> None:
    path = tmp_path / "session.pcm"
    recording = LearnerRecording(path, max_seconds=0.015)

    [item async for item in recorded(stream([frame(), frame()]), recording)]

    assert path.stat().st_size == 240 * 2


async def test_a_second_stream_adds_to_the_same_file(tmp_path: Path) -> None:
    path = tmp_path / "session.pcm"

    for _ in range(2):
        [item async for item in recorded(stream([frame()]), LearnerRecording(path))]

    assert path.stat().st_size == 2 * 160 * 2


async def test_no_speech_leaves_no_file(tmp_path: Path) -> None:
    path = tmp_path / "session.pcm"

    [item async for item in recorded(stream([]), LearnerRecording(path))]

    assert not path.exists()


async def test_write_failure_keeps_the_audio_flowing(tmp_path: Path) -> None:
    frames = [frame(), frame()]

    passed = [
        item async for item in recorded(stream(frames), LearnerRecording(tmp_path))
    ]

    assert passed == frames
