import argparse
import asyncio
import uuid
from typing import Any
from urllib.parse import urlencode

import httpx
from sqlalchemy import select

from app.db.all_models import (
    Message,
    PracticeSession,
    SessionReport,
    SpeechTranscript,
)
from app.db.session import engine, session_scope
from app.modules.reports.models import ReportStatus
from app.modules.reports.scoring import Skill
from app.modules.sessions.models import Speaker

API_URL = "http://localhost:8000/api/v1"
TEST_PAGE_URL = "http://localhost:8090/voice_test.html"
PLAYGROUND_URL = "https://agents-playground.livekit.io"
DEFAULT_EMAIL = "voice-test@example.com"
DEFAULT_PASSWORD = "speak-english-daily"
REPORT_COMMAND = "python -m app.devtools.voice_test report"


def sign_in(client: httpx.Client, email: str, password: str) -> dict[str, str]:
    login = client.post("/auth/login", data={"username": email, "password": password})
    if login.status_code == 401:
        client.post(
            "/auth/register",
            json={"email": email, "full_name": "Rahim Uddin", "password": password},
        ).raise_for_status()
        login = client.post(
            "/auth/login", data={"username": email, "password": password}
        )
    login.raise_for_status()
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def techtalk_community_id(client: httpx.Client, headers: dict[str, str]) -> str:
    communities: list[dict[str, Any]] = client.get(
        "/communities", headers=headers
    ).json()
    for community in communities:
        if community["name"] == "TechTalk" and len(community["members"]) >= 2:
            return str(community["id"])
    created = client.post(
        "/communities/from-template",
        headers=headers,
        json={"template_key": "techtalk"},
    )
    created.raise_for_status()
    return str(created.json()["id"])


def end_open_sessions(client: httpx.Client, headers: dict[str, str]) -> None:
    for session in client.get("/sessions", headers=headers).json():
        if session["status"] in ("created", "active"):
            client.post(f"/sessions/{session['id']}/end", headers=headers)


def start(email: str, password: str) -> None:
    with httpx.Client(base_url=API_URL, timeout=15) as client:
        headers = sign_in(client, email, password)
        community_id = techtalk_community_id(client, headers)
        end_open_sessions(client, headers)
        session = client.post(
            "/sessions", headers=headers, json={"community_id": community_id}
        )
        session.raise_for_status()
        session_id = session.json()["id"]
        join = client.post(f"/sessions/{session_id}/join", headers=headers)
        join.raise_for_status()
        token = join.json()

    page_link = (
        f"{TEST_PAGE_URL}#{urlencode({'url': token['url'], 'token': token['token']})}"
    )
    print(f"Session: {session_id}")
    print(f"Room:    {token['room_name']}")
    print(f"The join token expires in {token['expires_in'] // 60} minutes.\n")
    print("Test page (serve it first, see the backend README):")
    print(f"  {page_link}\n")
    print(f"Or the LiveKit Agents Playground ({PLAYGROUND_URL}), manual connection:")
    print(f"  URL:   {token['url']}")
    print(f"  Token: {token['token']}\n")
    print("After the talk:")
    print(f"  docker compose exec api {REPORT_COMMAND} {session_id}")


def overlapping_member_lines(messages: list[Message]) -> list[tuple[Message, Message]]:
    member_lines = sorted(
        (m for m in messages if m.speaker == Speaker.MEMBER), key=lambda m: m.start_ms
    )
    return [
        (earlier, later)
        for earlier, later in zip(member_lines, member_lines[1:], strict=False)
        if later.start_ms < earlier.end_ms
    ]


def seconds(milliseconds: int) -> str:
    return f"{milliseconds / 1000:6.1f}s"


def score_text(score: int | None) -> str:
    return "  —" if score is None else f"{score:3d}"


def evaluation_lines(evaluation: SessionReport | None) -> list[str]:
    if evaluation is None:
        return ["Evaluation: none (the session did not end normally)."]
    lines = [f"Evaluation: {evaluation.status}"]
    if evaluation.status is ReportStatus.FAILED:
        lines.append(f"  Error: {evaluation.error}")
    if evaluation.status is not ReportStatus.COMPLETED:
        return lines
    lines.append(f"  overall     {score_text(evaluation.overall_score)}")
    skills = evaluation.feedback.get("skills", {})
    for skill in (skill for skill in Skill if skill.value in skills):
        detail = skills[skill.value]
        lines.append(
            f"  {skill:<11} {score_text(detail['score'])}  {detail['summary']}"
        )
        for example in detail["examples"]:
            lines.append(
                f'      "{example["quote"]}" -> {example["suggestion"]}'
                f" ({example['issue']})"
            )
    lines.append("  pronunciation  unavailable (no audio is stored)")
    metrics = ", ".join(f"{key}={value}" for key, value in evaluation.metrics.items())
    lines.append(f"  Metrics: {metrics}")
    return lines


async def report(session_id: uuid.UUID) -> None:
    async with session_scope() as db:
        practice_session = await db.get(PracticeSession, session_id)
        if practice_session is None:
            print("Session not found.")
            return
        messages = list(
            (
                await db.scalars(
                    select(Message)
                    .where(Message.session_id == session_id)
                    .order_by(Message.start_ms)
                )
            ).all()
        )
        segments = list(
            (
                await db.scalars(
                    select(SpeechTranscript)
                    .where(SpeechTranscript.session_id == session_id)
                    .order_by(SpeechTranscript.start_ms)
                )
            ).all()
        )
        evaluation = await db.scalar(
            select(SessionReport).where(SessionReport.session_id == session_id)
        )

    planned = practice_session.planned_minutes
    print(f"Status: {practice_session.status}  planned: {planned} min")
    print(
        f"Started: {practice_session.started_at}  ended: {practice_session.ended_at}\n"
    )
    for message in messages:
        cut = " (interrupted)" if message.interrupted else ""
        when = seconds(message.start_ms)
        print(f"{when} {message.speaker_name:>8}: {message.text}{cut}")

    talk = {speaker: 0 for speaker in Speaker}
    for message in messages:
        talk[message.speaker] += message.end_ms - message.start_ms
    total = sum(talk.values()) or 1
    overlaps = overlapping_member_lines(messages)
    print(f"\nMessages: {len(messages)}  learner segments saved: {len(segments)}")
    print(f"Learner share of talk time: {talk[Speaker.USER] / total:.0%}")
    print(f"Overlapping member lines: {len(overlaps)}")
    for earlier, later in overlaps:
        when = seconds(later.start_ms)
        print(f"  {earlier.speaker_name} and {later.speaker_name} at {when}")
    print(f"Usage: {practice_session.usage}")
    print("\nLearner segments as speech-to-text heard them:")
    for segment in segments:
        print(f"{seconds(segment.start_ms)} {segment.text}")
    print()
    print("\n".join(evaluation_lines(evaluation)))
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Manual voice test helpers")
    commands = parser.add_subparsers(dest="command", required=True)
    start_parser = commands.add_parser("start", help="start a TechTalk session")
    start_parser.add_argument("--email", default=DEFAULT_EMAIL)
    start_parser.add_argument("--password", default=DEFAULT_PASSWORD)
    report_parser = commands.add_parser("report", help="show what a session saved")
    report_parser.add_argument("session_id", type=uuid.UUID)
    args = parser.parse_args()

    if args.command == "start":
        start(args.email, args.password)
    else:
        asyncio.run(report(args.session_id))


if __name__ == "__main__":
    main()
