import uuid

from app.core.enums import EnglishLevel
from app.realtime.orchestrator import Move, Turn
from app.realtime.personas import (
    BRIEF_REPLY_TOKENS,
    HISTORY_LINES,
    MAX_ASKED_QUESTIONS,
    MAX_HISTORY_LINE_CHARS,
    NORMAL_REPLY_TOKENS,
    CommunityContext,
    HistoryLine,
    MemberPersona,
    asked_questions,
    build_member_prompt,
    delivery_style,
    recent_history,
)

ALEX = MemberPersona(
    id=uuid.uuid4(),
    name="Alex",
    role="Senior Software Engineer",
    personality="Technical and analytical.",
    speaking_style="Clear, short sentences.",
    voice="Charon",
)
SARAH = MemberPersona(
    id=uuid.uuid4(),
    name="Sarah",
    role="Product Manager",
    personality="Curious and encouraging.",
    speaking_style="Warm, asks follow-up questions.",
    voice="Kore",
    instructions="Mention users often.",
)
TECHTALK = CommunityContext(
    name="TechTalk",
    description="A small software company.",
    community_type="company",
    conversation_style="professional",
    english_level=EnglishLevel.BEGINNER,
    topics=("Software architecture", "Artificial intelligence"),
)


def prompt_for(turn: Turn, history: list[HistoryLine] | None = None) -> str:
    member_prompt = build_member_prompt(
        turn, [ALEX, SARAH], TECHTALK, history or [], "Rahim"
    )
    return member_prompt.prompt


def test_system_prompt_describes_the_speaking_member() -> None:
    member_prompt = build_member_prompt(
        Turn(SARAH.id, Move.ASK_LEARNER, None), [ALEX, SARAH], TECHTALK, [], "Rahim"
    )

    system = member_prompt.system
    assert "You are Sarah, Product Manager at TechTalk" in system
    assert "Curious and encouraging." in system
    assert "Alex (Senior Software Engineer)" in system
    assert "Mention users often." in system
    assert "beginner" in system
    assert "Never correct Rahim's English" in system


def test_opening_introduces_the_member_and_the_topic() -> None:
    prompt = prompt_for(Turn(ALEX.id, Move.OPEN, "Software architecture"))

    assert "(nobody has spoken yet)" in prompt
    assert "Greet Rahim" in prompt
    assert "Software architecture" in prompt


def test_hand_over_names_the_other_member_and_spares_the_learner() -> None:
    prompt = prompt_for(
        Turn(SARAH.id, Move.HAND_OVER, "AI", addressee_id=ALEX.id),
    )

    assert "turn to Alex by name" in prompt
    assert "specific question about what Rahim just said" in prompt
    assert "Do not ask Rahim anything" in prompt


def test_asked_member_answers_the_colleague_before_asking_the_learner() -> None:
    prompt = prompt_for(
        Turn(ALEX.id, Move.ANSWER_COLLEAGUE, "AI", addressee_id=SARAH.id),
    )

    assert "Sarah just asked for your view" in prompt
    assert "First answer Sarah with your own opinion" in prompt
    assert "ask Rahim one open question about AI" in prompt


def test_wrap_up_does_not_ask_a_question() -> None:
    prompt = prompt_for(Turn(ALEX.id, Move.WRAP_UP, None))

    assert "say goodbye" in prompt
    assert "Do not ask a question" in prompt


def test_brief_turns_ask_for_one_sentence_and_fewer_tokens() -> None:
    brief = build_member_prompt(
        Turn(ALEX.id, Move.NUDGE, None, brief=True), [ALEX, SARAH], TECHTALK, [], "R"
    )
    normal = build_member_prompt(
        Turn(ALEX.id, Move.ASK_LEARNER, None), [ALEX, SARAH], TECHTALK, [], "R"
    )

    assert "one short sentence" in brief.prompt
    assert brief.max_tokens == BRIEF_REPLY_TOKENS
    assert "two short sentences" in normal.prompt
    assert normal.max_tokens == NORMAL_REPLY_TOKENS


def test_history_keeps_only_recent_lines_and_shortens_long_ones() -> None:
    history = [HistoryLine("Rahim", f"line {n}") for n in range(20)]
    history.append(HistoryLine("Alex", "x" * 1000))

    text = recent_history(history)

    lines = text.splitlines()
    assert len(lines) == HISTORY_LINES
    assert lines[0] == "Rahim: line 13"
    assert lines[-1] == "Alex: " + "x" * MAX_HISTORY_LINE_CHARS + "..."


def test_delivery_style_sets_a_pace_for_the_level() -> None:
    assert "slowly" in delivery_style(EnglishLevel.BEGINNER)
    assert "natural pace" in delivery_style(EnglishLevel.ADVANCED)


def test_asked_questions_come_from_members_across_the_whole_session() -> None:
    history = [
        HistoryLine("Alex", "Nice to meet you. What do you build at work?"),
        HistoryLine("Rahim", "Do you mean my job? I build web apps."),
    ]
    history += [HistoryLine("Rahim", f"filler {n}") for n in range(20)]
    history.append(HistoryLine("Sarah", "Cool!  Who uses   your apps? Tell me."))
    history.append(HistoryLine("Alex", "What do you build at work?"))

    questions = asked_questions(history, {"Alex", "Sarah"})

    assert questions == ["What do you build at work?", "Who uses your apps?"]


def test_asked_questions_keep_only_the_latest() -> None:
    history = [HistoryLine("Alex", f"Question {n}?") for n in range(30)]

    questions = asked_questions(history, {"Alex"})

    assert len(questions) == MAX_ASKED_QUESTIONS
    assert questions[-1] == "Question 29?"


def test_prompt_lists_earlier_questions_so_they_are_not_repeated() -> None:
    history = [HistoryLine("Sarah", "Which language do you use most?")]
    history += [HistoryLine("Rahim", f"line {n}") for n in range(HISTORY_LINES)]

    prompt = prompt_for(Turn(ALEX.id, Move.ASK_LEARNER, "AI"), history)

    assert "Questions already asked in this session" in prompt
    assert "- Which language do you use most?" in prompt


def test_nudge_and_wrap_up_do_not_list_earlier_questions() -> None:
    history = [HistoryLine("Sarah", "Which language do you use most?")]

    for move in (Move.NUDGE, Move.WRAP_UP):
        prompt = prompt_for(Turn(ALEX.id, move, None), history)
        assert "Questions already asked" not in prompt


def test_prompt_has_no_question_list_before_any_question() -> None:
    history = [HistoryLine("Rahim", "Hello! How are you?")]

    prompt = prompt_for(Turn(ALEX.id, Move.ASK_LEARNER, None), history)

    assert "Questions already asked" not in prompt


def test_repeat_asks_the_speakers_own_last_question_again() -> None:
    history = [
        HistoryLine("Alex", "Welcome! What do you build at work?"),
        HistoryLine("Sarah", "Nice. Do you enjoy it?"),
        HistoryLine("Alex", "Good point. Which language do you use most?"),
        HistoryLine("Rahim", "Can you repeat the question?"),
    ]

    prompt = prompt_for(Turn(ALEX.id, Move.REPEAT_QUESTION, "AI"), history)

    assert 'Your question was: "Which language do you use most?"' in prompt
    assert "Do not ask a different question" in prompt
    assert "Questions already asked" not in prompt


def test_repeat_without_an_earlier_question_repeats_the_last_point() -> None:
    history = [
        HistoryLine("Sarah", "I think tests save us a lot of time."),
        HistoryLine("Rahim", "Sorry?"),
    ]

    prompt = prompt_for(Turn(SARAH.id, Move.REPEAT_QUESTION, "AI"), history)

    assert "Repeat your last point" in prompt
    assert "Your question was" not in prompt
