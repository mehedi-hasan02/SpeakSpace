import asyncio
from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any, cast

from livekit import rtc
from livekit.agents import vad

from app.realtime.speech_gate import SpeechGate


def make_frames(count: int) -> list[rtc.AudioFrame]:
    return [
        rtc.AudioFrame.create(
            sample_rate=16_000, num_channels=1, samples_per_channel=1_600
        )
        for _ in range(count)
    ]


def positions(sent: list[rtc.AudioFrame], frames: list[rtc.AudioFrame]) -> list[int]:
    index = {id(frame): number for number, frame in enumerate(frames)}
    return [index[id(frame)] for frame in sent]


def gate_for_tests() -> SpeechGate:
    return SpeechGate(cast(Any, None), preroll_seconds=0.3, tail_seconds=0.2)


def test_silence_is_held_back_and_only_the_latest_moment_is_kept() -> None:
    gate = gate_for_tests()
    frames = make_frames(10)

    sent = [passed for frame in frames for passed in gate.pass_frame(frame)]

    assert sent == []
    assert positions(list(gate.held), frames) == [7, 8, 9]


def test_speech_sends_the_moment_before_it_then_the_speech() -> None:
    gate = gate_for_tests()
    frames = make_frames(8)
    for frame in frames[:5]:
        gate.pass_frame(frame)

    gate.on_speech_start()
    sent = [passed for frame in frames[5:] for passed in gate.pass_frame(frame)]

    assert positions(sent, frames) == [2, 3, 4, 5, 6, 7]
    assert not gate.held


def test_a_short_tail_follows_the_end_of_speech() -> None:
    gate = gate_for_tests()
    frames = make_frames(6)
    gate.on_speech_start()
    gate.pass_frame(frames[0])

    gate.on_speech_end()
    sent = [passed for frame in frames[1:] for passed in gate.pass_frame(frame)]

    assert positions(sent, frames) == [1, 2]
    assert positions(list(gate.held), frames) == [3, 4, 5]


def test_speech_that_resumes_during_the_tail_keeps_flowing() -> None:
    gate = gate_for_tests()
    frames = make_frames(4)
    gate.on_speech_start()
    gate.on_speech_end()
    gate.pass_frame(frames[0])

    gate.on_speech_start()
    sent = [passed for frame in frames[1:] for passed in gate.pass_frame(frame)]

    assert positions(sent, frames) == [1, 2, 3]


def test_gate_counts_heard_and_sent_audio() -> None:
    gate = gate_for_tests()
    frames = make_frames(10)
    for frame in frames[:5]:
        gate.pass_frame(frame)
    gate.on_speech_start()
    for frame in frames[5:]:
        gate.pass_frame(frame)

    assert round(gate.heard_seconds, 3) == 1.0
    assert round(gate.sent_seconds, 3) == 0.8


class FakeVADStream:
    def __init__(self, schedule: dict[int, vad.VADEventType]) -> None:
        self.schedule = schedule
        self.events: asyncio.Queue[vad.VADEventType] = asyncio.Queue()
        self.pushed = 0
        self.closed = False

    def push_frame(self, frame: rtc.AudioFrame) -> None:
        if self.pushed in self.schedule:
            self.events.put_nowait(self.schedule[self.pushed])
        self.pushed += 1

    async def aclose(self) -> None:
        self.closed = True

    def __aiter__(self) -> "FakeVADStream":
        return self

    async def __anext__(self) -> Any:
        return SimpleNamespace(type=await self.events.get())


class FakeVAD:
    def __init__(self, stream: FakeVADStream) -> None:
        self.fake_stream = stream

    def stream(self) -> FakeVADStream:
        return self.fake_stream


async def play(frames: list[rtc.AudioFrame]) -> AsyncIterator[rtc.AudioFrame]:
    for frame in frames:
        yield frame
        await asyncio.sleep(0.001)


async def test_filter_sends_only_speech_and_closes_its_detector() -> None:
    stream = FakeVADStream(
        {4: vad.VADEventType.START_OF_SPEECH, 7: vad.VADEventType.END_OF_SPEECH}
    )
    gate = SpeechGate(cast(Any, FakeVAD(stream)), preroll_seconds=0.2, tail_seconds=0.2)
    frames = make_frames(14)

    sent = [frame async for frame in gate.filter(play(frames))]

    assert positions(sent, frames) == [3, 4, 5, 6, 7, 8, 9]
    assert stream.closed
