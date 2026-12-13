import pytest

from app.modules.reports.progress import Trend, average, trend


@pytest.mark.parametrize(
    ("scores", "expected"),
    [
        ([], None),
        ([70], None),
        ([60, 70], Trend.UP),
        ([70, 60], Trend.DOWN),
        ([70, 72], Trend.STEADY),
        ([50, 60, 62, 64], Trend.UP),
        ([40, 40, 40, 80, 70, 71, 72], Trend.UP),
        ([90, 50, 50, 50, 50, 50], Trend.DOWN),
    ],
)
def test_trend_compares_recent_sessions_with_earlier_ones(
    scores: list[int], expected: Trend | None
) -> None:
    assert trend(scores) is expected


def test_trend_looks_only_at_the_last_few_sessions_of_each_half() -> None:
    assert trend([10, 10, 70, 70, 70, 70, 70, 70, 70, 70]) is Trend.STEADY


def test_average_is_rounded_and_empty_is_none() -> None:
    assert average([70, 75, 81]) == 75.3
    assert average([]) is None
