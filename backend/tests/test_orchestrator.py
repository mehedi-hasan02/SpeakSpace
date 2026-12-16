import uuid

import pytest

from app.realtime.orchestrator import (
    ConversationState,
    Move,
    Rules,
    Turn,
    opening_turn,
    turn_after_learner,
    turn_after_member,
    turn_while_waiting,
)

ALEX = uuid.uuid4()
SARAH = uuid.uuid4()
DAVID = uuid.uuid4()
RULES = Rules()
EARLY = 60.0
TOPICS = ("Software architecture", "Artificial intelligence")


def new_state(*members: uuid.UUID) -> ConversationState:
    return ConversationState(
        member_ids=members or (ALEX, SARAH), topics=TOPICS, planned_seconds=600
    )


def speak(state: ConversationState, turn: Turn, seconds: float = 5.0) -> None:
    state.record_member_turn(turn, seconds)


def test_conversation_needs_two_members() -> None:
    with pytest.raises(ValueError):
        ConversationState(member_ids=(ALEX,), topics=TOPICS, planned_seconds=600)


def test_first_member_opens_on_the_first_topic() -> None:
    turn = opening_turn(new_state())

    assert turn == Turn(ALEX, Move.OPEN, "Software architecture")


def test_same_member_never_speaks_twice_in_a_row() -> None:
    state = new_state()
    turn = opening_turn(state)
    speakers = [turn.member_id]
    for _ in range(10):
        speak(state, turn)
        state.record_learner_turn(5.0)
        turn = turn_after_learner(state, RULES, EARLY)
        speakers.append(turn.member_id)

    assert all(a != b for a, b in zip(speakers, speakers[1:], strict=False))


def test_least_heard_member_speaks_next_among_three() -> None:
    state = new_state(ALEX, SARAH, DAVID)
    speak(state, Turn(ALEX, Move.OPEN, None), seconds=10)
    speak(state, Turn(SARAH, Move.ASK_LEARNER, None), seconds=10)
    state.record_learner_turn(30.0)

    turn = turn_after_learner(state, RULES, EARLY)

    assert turn.member_id == DAVID


def test_quiet_learner_gets_a_short_question() -> None:
    state = new_state()
    speak(state, opening_turn(state), seconds=20)
    state.record_learner_turn(2.0)

    turn = turn_after_learner(state, RULES, EARLY)

    assert turn.move == Move.ASK_LEARNER
    assert turn.brief is True


def test_learner_in_target_range_gets_a_normal_question() -> None:
    state = new_state()
    speak(state, opening_turn(state), seconds=11)
    state.record_learner_turn(9.0)

    turn = turn_after_learner(state, RULES, EARLY)

    assert turn.move == Move.ASK_LEARNER
    assert turn.brief is False


def test_talkative_learner_hears_members_ask_and_answer_each_other_once() -> None:
    state = new_state()
    speak(state, opening_turn(state), seconds=5)
    state.record_learner_turn(30.0)

    hand_over = turn_after_learner(state, RULES, EARLY)
    speak(state, hand_over)
    follow_up = turn_after_member(state, RULES, EARLY)
    assert follow_up is not None
    speak(state, follow_up)

    assert hand_over == Turn(SARAH, Move.HAND_OVER, TOPICS[0], addressee_id=ALEX)
    assert follow_up == Turn(
        ALEX, Move.ANSWER_COLLEAGUE, TOPICS[0], addressee_id=SARAH, brief=False
    )
    assert turn_after_member(state, RULES, EARLY) is None


def test_members_wait_for_the_learner_after_asking_a_question() -> None:
    state = new_state()
    speak(state, opening_turn(state))

    assert turn_after_member(state, RULES, EARLY) is None


def test_topic_changes_after_enough_learner_turns() -> None:
    state = new_state()
    turn = opening_turn(state)
    for _ in range(RULES.learner_turns_per_topic):
        speak(state, turn, seconds=5)
        state.record_learner_turn(5.0)
        turn = turn_after_learner(state, RULES, EARLY)

    assert turn.move == Move.NEW_TOPIC
    assert turn.topic == "Artificial intelligence"
    speak(state, turn)
    assert state.current_topic == "Artificial intelligence"
    assert state.learner_turns_on_topic == 0


def test_topics_cycle_back_to_the_first_one() -> None:
    state = new_state()
    state.topic_index = len(TOPICS) - 1

    speak(state, Turn(ALEX, Move.NEW_TOPIC, TOPICS[0]))

    assert state.current_topic == TOPICS[0]


def test_community_without_topics_still_talks() -> None:
    state = ConversationState(member_ids=(ALEX, SARAH), topics=(), planned_seconds=600)
    speak(state, opening_turn(state))
    for _ in range(RULES.learner_turns_per_topic):
        state.record_learner_turn(5.0)

    turn = turn_after_learner(state, RULES, EARLY)

    assert turn.move == Move.NEW_TOPIC
    assert turn.topic is None


def test_short_silence_is_left_alone() -> None:
    state = new_state()
    speak(state, opening_turn(state))

    turn = turn_while_waiting(state, RULES, EARLY, silence_seconds=3)

    assert turn is None


def test_long_silence_gets_a_simpler_question_from_another_member() -> None:
    state = new_state()
    speak(state, opening_turn(state))

    turn = turn_while_waiting(state, RULES, EARLY, silence_seconds=9)

    assert turn == Turn(SARAH, Move.NUDGE, TOPICS[0], brief=True)


def test_repeated_silence_moves_to_a_new_topic() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    for _ in range(RULES.max_nudges):
        nudge = turn_while_waiting(state, RULES, EARLY, silence_seconds=9)
        assert nudge is not None
        assert nudge.move == Move.NUDGE
        speak(state, nudge)

    turn = turn_while_waiting(state, RULES, EARLY, silence_seconds=9)

    assert turn is not None
    assert turn.move == Move.NEW_TOPIC
    speak(state, turn)
    assert state.nudges == 0


def test_learner_answer_resets_the_nudges() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    nudge = turn_while_waiting(state, RULES, EARLY, silence_seconds=9)
    assert nudge is not None
    speak(state, nudge)

    state.record_learner_turn(4.0)

    assert state.nudges == 0


def test_wrap_up_starts_one_minute_before_the_end() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    state.record_learner_turn(5.0)

    before = turn_after_learner(state, RULES, elapsed_seconds=539)
    at = turn_after_learner(state, RULES, elapsed_seconds=540)

    assert before.move != Move.WRAP_UP
    assert at.move == Move.WRAP_UP
    assert at.member_id == SARAH


def test_wrap_up_also_happens_while_waiting_in_silence() -> None:
    state = new_state()
    speak(state, opening_turn(state))

    turn = turn_while_waiting(state, RULES, elapsed_seconds=545, silence_seconds=1)

    assert turn is not None
    assert turn.move == Move.WRAP_UP


def test_nothing_happens_after_wrap_up() -> None:
    state = new_state()
    speak(state, Turn(SARAH, Move.WRAP_UP, None))

    assert state.wrapped_up is True
    assert turn_while_waiting(state, RULES, 560, silence_seconds=30) is None
    assert turn_after_member(state, RULES, 560) is None


def test_learner_share_counts_everyone() -> None:
    state = new_state()
    assert state.learner_share == 0.0

    speak(state, Turn(ALEX, Move.OPEN, None), seconds=6)
    speak(state, Turn(SARAH, Move.ASK_LEARNER, None), seconds=6)
    state.record_learner_turn(8.0)

    assert state.learner_share == pytest.approx(0.4)


def test_request_to_repeat_goes_back_to_the_member_who_asked() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    state.record_learner_turn(2.0, answered=False)

    turn = turn_after_learner(state, RULES, EARLY, wants_repeat=True)

    assert turn == Turn(ALEX, Move.REPEAT_QUESTION, "Software architecture")


def test_request_to_repeat_does_not_count_as_an_answer() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    for _ in range(RULES.learner_turns_per_topic - 1):
        state.record_learner_turn(5.0)
    state.record_learner_turn(2.0, answered=False)

    turn = turn_after_learner(state, RULES, EARLY)

    assert state.learner_turns_on_topic == RULES.learner_turns_per_topic - 1
    assert turn.move != Move.NEW_TOPIC


def test_request_to_repeat_is_answered_even_when_the_learner_talked_a_lot() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    state.record_learner_turn(60.0, answered=False)

    turn = turn_after_learner(state, RULES, EARLY, wants_repeat=True)

    assert turn.move == Move.REPEAT_QUESTION


def test_wrap_up_comes_before_a_request_to_repeat() -> None:
    state = new_state()
    speak(state, opening_turn(state))
    state.record_learner_turn(2.0, answered=False)

    turn = turn_after_learner(state, RULES, 600, wants_repeat=True)

    assert turn.move == Move.WRAP_UP


def test_request_to_repeat_before_anyone_spoke_goes_to_the_first_member() -> None:
    state = new_state()
    state.record_learner_turn(2.0, answered=False)

    turn = turn_after_learner(state, RULES, EARLY, wants_repeat=True)

    assert turn.member_id == ALEX
