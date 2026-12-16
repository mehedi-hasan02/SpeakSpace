import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from app.core.enums import EnglishLevel
from app.realtime.orchestrator import Move, Turn

HISTORY_LINES = 8
MAX_HISTORY_LINE_CHARS = 300
BRIEF_REPLY_TOKENS = 60
NORMAL_REPLY_TOKENS = 100
MAX_ASKED_QUESTIONS = 12
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
MOVES_WITH_NEW_QUESTION = frozenset(
    {Move.OPEN, Move.ASK_LEARNER, Move.HAND_OVER, Move.ANSWER_COLLEAGUE, Move.NEW_TOPIC}
)

LEVEL_GUIDANCE = {
    EnglishLevel.BEGINNER: (
        "The learner is a beginner. Use very common words, short simple sentences "
        "and no idioms."
    ),
    EnglishLevel.INTERMEDIATE: (
        "The learner is intermediate. Use everyday words and clear sentences. "
        "Avoid rare idioms."
    ),
    EnglishLevel.ADVANCED: (
        "The learner is advanced. Speak naturally, as you would with a colleague."
    ),
}


PACE_GUIDANCE = {
    EnglishLevel.BEGINNER: "Speak slowly and very clearly.",
    EnglishLevel.INTERMEDIATE: "Speak at a calm, clear pace.",
    EnglishLevel.ADVANCED: "Speak at a natural pace.",
}


@dataclass(frozen=True)
class MemberPersona:
    id: uuid.UUID
    name: str
    role: str
    personality: str
    speaking_style: str
    voice: str
    instructions: str | None = None


@dataclass(frozen=True)
class CommunityContext:
    name: str
    description: str | None
    community_type: str
    conversation_style: str
    english_level: EnglishLevel
    topics: tuple[str, ...]


@dataclass(frozen=True)
class HistoryLine:
    speaker_name: str
    text: str


@dataclass(frozen=True)
class MemberPrompt:
    system: str
    prompt: str
    max_tokens: int


def system_prompt(
    member: MemberPersona,
    community: CommunityContext,
    others: Sequence[MemberPersona],
    learner_name: str,
) -> str:
    colleagues = ", ".join(f"{other.name} ({other.role})" for other in others)
    topics = ", ".join(community.topics) or "everyday subjects"
    lines = [
        f"You are {member.name}, {member.role} at {community.name}, "
        f"a {community.community_type}.",
        community.description or "",
        f"Your personality: {member.personality}",
        f"Your speaking style: {member.speaking_style}",
        f"You are in a live voice conversation with {learner_name}, "
        f"who is practising English, and with {colleagues}.",
        f"The conversation style is {community.conversation_style}. "
        f"Usual topics: {topics}.",
        LEVEL_GUIDANCE[community.english_level],
        "Rules:",
        "- Say only your own words, without your name in front.",
        "- This is spoken audio: no lists, markdown, emoji or stage directions.",
        f"- Never correct {learner_name}'s English. Just keep the talk going.",
        "- Never speak for anyone else and never invent what they said.",
        "- If the last words seem cut off, reply to what you understood.",
        "- If the talk drifts away from the usual topics, gently bring it back.",
    ]
    if member.instructions:
        lines.append(f"- {member.instructions}")
    return "\n".join(line for line in lines if line)


def recent_history(history: Sequence[HistoryLine]) -> str:
    lines = []
    for line in history[-HISTORY_LINES:]:
        text = line.text.strip()
        if len(text) > MAX_HISTORY_LINE_CHARS:
            text = text[:MAX_HISTORY_LINE_CHARS].rstrip() + "..."
        lines.append(f"{line.speaker_name}: {text}")
    return "\n".join(lines)


def questions_in(text: str) -> list[str]:
    sentences = SENTENCE_BREAK.split(" ".join(text.split()))
    return [sentence for sentence in sentences if sentence.endswith("?")]


def asked_questions(
    history: Sequence[HistoryLine], member_names: set[str]
) -> list[str]:
    questions: list[str] = []
    for line in history:
        if line.speaker_name not in member_names:
            continue
        for question in questions_in(line.text):
            if question not in questions:
                questions.append(question)
    return questions[-MAX_ASKED_QUESTIONS:]


def last_question(history: Sequence[HistoryLine], speaker_name: str) -> str | None:
    for line in reversed(history):
        if line.speaker_name != speaker_name:
            continue
        questions = questions_in(line.text)
        if questions:
            return questions[-1]
    return None


def repeat_guard(turn: Turn, questions: Sequence[str]) -> str:
    if turn.move not in MOVES_WITH_NEW_QUESTION or not questions:
        return ""
    listed = "\n".join(f"- {question}" for question in questions)
    return (
        "\n\nQuestions already asked in this session. Do not ask any of them "
        f"again, or one that means the same; ask something new:\n{listed}"
    )


def repeat_instruction(learner_name: str, question: str | None) -> str:
    if question is None:
        return (
            f"{learner_name} asked you to say that again. Repeat your last point "
            "slowly in simpler words. Do not ask anything new."
        )
    return (
        f"{learner_name} did not catch your question and asked you to repeat it. "
        f'Your question was: "{question}" Ask it again slowly and clearly, with '
        "the same meaning, in the same or simpler words. Do not ask a different "
        "question and do not change the topic."
    )


def move_instruction(
    turn: Turn,
    members: dict[uuid.UUID, MemberPersona],
    learner_name: str,
    question_to_repeat: str | None,
) -> str:
    topic = turn.topic or "one of the usual topics"
    match turn.move:
        case Move.OPEN:
            return (
                f"Start the conversation. Greet {learner_name} warmly, say your "
                f"name and role in a few words, mention {topic}, and ask "
                f"{learner_name} one easy question about it."
            )
        case Move.ASK_LEARNER:
            return (
                f"React to what was just said, then ask {learner_name} one open "
                f"question about {topic}."
            )
        case Move.HAND_OVER:
            addressee = members[turn.addressee_id].name if turn.addressee_id else ""
            return (
                f"React briefly to {learner_name}, then turn to {addressee} by name "
                f"and ask them one short, specific question about what "
                f"{learner_name} just said. Do not ask {learner_name} anything."
            )
        case Move.ANSWER_COLLEAGUE:
            asker = members[turn.addressee_id].name if turn.addressee_id else ""
            return (
                f"{asker} just asked for your view. First answer {asker} with your "
                f"own opinion, then ask {learner_name} one open question about "
                f"{topic}."
            )
        case Move.NEW_TOPIC:
            return (
                f"Move the conversation smoothly to {topic} and ask "
                f"{learner_name} one question about it."
            )
        case Move.NUDGE:
            return (
                f"{learner_name} has not answered yet. Kindly ask the last question "
                "again in simpler words, maybe with a small example."
            )
        case Move.REPEAT_QUESTION:
            return repeat_instruction(learner_name, question_to_repeat)
        case Move.WRAP_UP:
            return (
                f"Time is almost up. Thank {learner_name}, mention one thing you "
                "liked from what they said, and say goodbye. Do not ask a question."
            )


def length_instruction(turn: Turn) -> str:
    return (
        "Use one short sentence." if turn.brief else "Use at most two short sentences."
    )


def build_member_prompt(
    turn: Turn,
    members: Sequence[MemberPersona],
    community: CommunityContext,
    history: Sequence[HistoryLine],
    learner_name: str,
) -> MemberPrompt:
    by_id = {member.id: member for member in members}
    speaker = by_id[turn.member_id]
    others = [member for member in members if member.id != speaker.id]
    conversation = recent_history(history) or "(nobody has spoken yet)"
    questions = asked_questions(history, {member.name for member in members})
    instruction = move_instruction(
        turn, by_id, learner_name, last_question(history, speaker.name)
    )
    prompt = (
        f"Conversation so far:\n{conversation}\n\n"
        f"Your turn, {speaker.name}. {instruction} "
        f"{length_instruction(turn)}{repeat_guard(turn, questions)}"
    )
    return MemberPrompt(
        system=system_prompt(speaker, community, others, learner_name),
        prompt=prompt,
        max_tokens=BRIEF_REPLY_TOKENS if turn.brief else NORMAL_REPLY_TOKENS,
    )


def delivery_style(level: EnglishLevel) -> str:
    return f"Friendly and natural, like a colleague. {PACE_GUIDANCE[level]}"
