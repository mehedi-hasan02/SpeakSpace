from dataclasses import asdict, dataclass, replace
from statistics import mean, median
from typing import Any

from app.core.words import non_english_words_in, words_in

SHORT_TURN_WORDS = 3
MAX_REPLY_DELAY_MS = 15_000
DIVERSITY_WINDOW = 25
FILLERS = frozenset({"um", "umm", "uh", "uhh", "uhm", "er", "erm", "hmm"})


@dataclass(frozen=True)
class TimedLine:
    text: str
    start_ms: int
    end_ms: int

    @property
    def duration_ms(self) -> int:
        return max(0, self.end_ms - self.start_ms)


@dataclass(frozen=True)
class FluencyMetrics:
    learner_turns: int
    learner_words: int
    speaking_seconds: float
    words_per_minute: float | None
    mean_words_per_turn: float | None
    short_turn_share: float | None
    median_reply_delay_seconds: float | None
    learner_talk_share: float | None
    filler_count: int
    fillers_per_100_words: float | None
    lexical_diversity: float | None
    non_english_words: int
    english_share: float | None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def ratio(part: float, whole: float, digits: int = 2) -> float | None:
    if whole <= 0:
        return None
    return round(part / whole, digits)


def words_per_minute(word_count: int, speaking_ms: int) -> float | None:
    if speaking_ms <= 0:
        return None
    return round(word_count / (speaking_ms / 60_000), 1)


def reply_delays_ms(
    learner_turns: list[TimedLine], member_lines: list[TimedLine]
) -> list[int]:
    delays: list[int] = []
    previous_learner_end = -1
    for turn in sorted(learner_turns, key=lambda line: line.start_ms):
        answered = [
            line
            for line in member_lines
            if previous_learner_end <= line.end_ms <= turn.start_ms
        ]
        if answered:
            delay = turn.start_ms - max(line.end_ms for line in answered)
            if delay <= MAX_REPLY_DELAY_MS:
                delays.append(delay)
        previous_learner_end = turn.end_ms
    return delays


def moving_type_token_ratio(
    words: list[str], window: int = DIVERSITY_WINDOW
) -> float | None:
    if len(words) < window:
        return None
    ratios = [
        len(set(words[start : start + window])) / window
        for start in range(len(words) - window + 1)
    ]
    return round(mean(ratios), 2)


def with_filler_count(metrics: FluencyMetrics, filler_count: int) -> FluencyMetrics:
    return replace(
        metrics,
        filler_count=filler_count,
        fillers_per_100_words=ratio(
            filler_count * 100, metrics.learner_words, digits=1
        ),
    )


def fluency_metrics(
    learner_turns: list[TimedLine], member_lines: list[TimedLine]
) -> FluencyMetrics:
    turn_words = [[word.lower() for word in words_in(t.text)] for t in learner_turns]
    all_words = [word for words in turn_words for word in words]
    word_count = len(all_words)
    learner_ms = sum(turn.duration_ms for turn in learner_turns)
    member_ms = sum(line.duration_ms for line in member_lines)
    filler_count = sum(1 for word in all_words if word in FILLERS)
    non_english_count = sum(len(non_english_words_in(t.text)) for t in learner_turns)
    delays = reply_delays_ms(learner_turns, member_lines)
    turn_count = len(learner_turns)

    return FluencyMetrics(
        learner_turns=turn_count,
        learner_words=word_count,
        speaking_seconds=round(learner_ms / 1000, 1),
        words_per_minute=words_per_minute(word_count, learner_ms),
        mean_words_per_turn=ratio(word_count, turn_count, digits=1),
        short_turn_share=ratio(
            sum(1 for words in turn_words if len(words) <= SHORT_TURN_WORDS),
            turn_count,
        ),
        median_reply_delay_seconds=(
            round(median(delays) / 1000, 1) if delays else None
        ),
        learner_talk_share=ratio(learner_ms, learner_ms + member_ms),
        filler_count=filler_count,
        fillers_per_100_words=ratio(filler_count * 100, word_count, digits=1),
        lexical_diversity=moving_type_token_ratio(all_words),
        non_english_words=non_english_count,
        english_share=ratio(word_count, word_count + non_english_count),
    )
