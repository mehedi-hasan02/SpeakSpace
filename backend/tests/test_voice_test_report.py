import uuid

from app.devtools.voice_test import evaluation_lines, overlapping_member_lines
from app.modules.reports.models import ReportStatus, SessionReport
from app.modules.sessions.models import Message, Speaker

SESSION_ID = uuid.uuid4()


def line(speaker: Speaker, name: str, start_ms: int, end_ms: int) -> Message:
    return Message(
        session_id=SESSION_ID,
        speaker=speaker,
        speaker_name=name,
        text="...",
        start_ms=start_ms,
        end_ms=end_ms,
    )


def test_back_to_back_member_lines_do_not_overlap() -> None:
    messages = [
        line(Speaker.MEMBER, "Alex", 0, 3000),
        line(Speaker.MEMBER, "Sarah", 3000, 6000),
    ]

    assert overlapping_member_lines(messages) == []


def test_members_talking_at_once_are_reported() -> None:
    alex = line(Speaker.MEMBER, "Alex", 0, 4000)
    sarah = line(Speaker.MEMBER, "Sarah", 3500, 6000)

    assert overlapping_member_lines([sarah, alex]) == [(alex, sarah)]


def test_learner_interrupting_a_member_is_not_an_overlap() -> None:
    messages = [
        line(Speaker.MEMBER, "Alex", 0, 4000),
        line(Speaker.USER, "Rahim", 3000, 5000),
        line(Speaker.MEMBER, "Sarah", 5500, 7000),
    ]

    assert overlapping_member_lines(messages) == []


def test_evaluation_lines_without_a_report() -> None:
    assert evaluation_lines(None) == [
        "Evaluation: none (the session did not end normally)."
    ]


def test_evaluation_lines_show_a_failure() -> None:
    failed = SessionReport(
        session_id=SESSION_ID,
        user_id=uuid.uuid4(),
        status=ReportStatus.FAILED,
        error="Gemini returned 429: quota",
    )

    assert evaluation_lines(failed) == [
        "Evaluation: failed",
        "  Error: Gemini returned 429: quota",
    ]


def test_evaluation_lines_show_scores_examples_and_metrics() -> None:
    completed = SessionReport(
        session_id=SESSION_ID,
        user_id=uuid.uuid4(),
        status=ReportStatus.COMPLETED,
        overall_score=71,
        metrics={"learner_words": 140},
        feedback={
            "skills": {
                "grammar": {
                    "score": 64,
                    "summary": "Some slips.",
                    "examples": [
                        {
                            "quote": "We was",
                            "issue": "Agreement",
                            "suggestion": "We were",
                        }
                    ],
                },
                "vocabulary": {"score": None, "summary": "Too short.", "examples": []},
            }
        },
    )

    assert evaluation_lines(completed) == [
        "Evaluation: completed",
        "  overall      71",
        "  grammar      64  Some slips.",
        '      "We was" -> We were (Agreement)',
        "  vocabulary    —  Too short.",
        "  pronunciation  unavailable (no audio is stored)",
        "  Metrics: learner_words=140",
    ]
