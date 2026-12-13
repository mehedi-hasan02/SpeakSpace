from enum import StrEnum
from statistics import mean

TREND_THRESHOLD = 3.0
TREND_WINDOW = 3


class Trend(StrEnum):
    UP = "up"
    DOWN = "down"
    STEADY = "steady"


def trend(scores: list[int]) -> Trend | None:
    if len(scores) < 2:
        return None
    half = len(scores) // 2
    earlier = scores[:half][-TREND_WINDOW:]
    recent = scores[half:][-TREND_WINDOW:]
    change = mean(recent) - mean(earlier)
    if change >= TREND_THRESHOLD:
        return Trend.UP
    if change <= -TREND_THRESHOLD:
        return Trend.DOWN
    return Trend.STEADY


def average(scores: list[int]) -> float | None:
    return round(mean(scores), 1) if scores else None
