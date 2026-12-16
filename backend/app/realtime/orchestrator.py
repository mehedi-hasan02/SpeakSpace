import uuid
from dataclasses import dataclass, field
from enum import StrEnum


class Move(StrEnum):
    OPEN = "open"
    ASK_LEARNER = "ask_learner"
    HAND_OVER = "hand_over"
    ANSWER_COLLEAGUE = "answer_colleague"
    NEW_TOPIC = "new_topic"
    NUDGE = "nudge"
    REPEAT_QUESTION = "repeat_question"
    WRAP_UP = "wrap_up"


@dataclass(frozen=True)
class Rules:
    min_learner_share: float = 0.40
    max_learner_share: float = 0.50
    silence_nudge_seconds: float = 8.0
    max_nudges: int = 2
    learner_turns_per_topic: int = 4
    wrap_up_seconds: float = 60.0


@dataclass(frozen=True)
class Turn:
    member_id: uuid.UUID
    move: Move
    topic: str | None
    addressee_id: uuid.UUID | None = None
    brief: bool = False


@dataclass
class ConversationState:
    member_ids: tuple[uuid.UUID, ...]
    topics: tuple[str, ...]
    planned_seconds: float
    learner_seconds: float = 0.0
    member_seconds: dict[uuid.UUID, float] = field(default_factory=dict)
    last_member_id: uuid.UUID | None = None
    last_move: Move | None = None
    last_addressee_id: uuid.UUID | None = None
    topic_index: int = 0
    learner_turns_on_topic: int = 0
    nudges: int = 0
    wrapped_up: bool = False

    def __post_init__(self) -> None:
        if len(self.member_ids) < 2:
            raise ValueError("A conversation needs at least two members.")

    @property
    def current_topic(self) -> str | None:
        return self.topics[self.topic_index] if self.topics else None

    @property
    def next_topic_index(self) -> int:
        return (self.topic_index + 1) % len(self.topics) if self.topics else 0

    @property
    def learner_share(self) -> float:
        total = self.learner_seconds + sum(self.member_seconds.values())
        return self.learner_seconds / total if total else 0.0

    def record_learner_turn(self, seconds: float, answered: bool = True) -> None:
        self.learner_seconds += seconds
        if answered:
            self.learner_turns_on_topic += 1
        self.nudges = 0

    def record_member_turn(self, turn: Turn, seconds: float) -> None:
        self.member_seconds[turn.member_id] = (
            self.member_seconds.get(turn.member_id, 0.0) + seconds
        )
        self.last_member_id = turn.member_id
        self.last_move = turn.move
        self.last_addressee_id = turn.addressee_id
        if turn.move == Move.NUDGE:
            self.nudges += 1
        elif turn.move == Move.NEW_TOPIC:
            self.topic_index = self.next_topic_index
            self.learner_turns_on_topic = 0
            self.nudges = 0
        elif turn.move == Move.WRAP_UP:
            self.wrapped_up = True


def least_heard_member(state: ConversationState, excluded: set[uuid.UUID]) -> uuid.UUID:
    candidates = [m for m in state.member_ids if m not in excluded]
    return min(candidates, key=lambda member: state.member_seconds.get(member, 0.0))


def next_speaker(state: ConversationState) -> uuid.UUID:
    excluded = {state.last_member_id} if state.last_member_id else set()
    return least_heard_member(state, excluded)


def is_time_to_wrap_up(
    state: ConversationState, rules: Rules, elapsed_seconds: float
) -> bool:
    return (
        not state.wrapped_up
        and elapsed_seconds >= state.planned_seconds - rules.wrap_up_seconds
    )


def learner_needs_more_room(state: ConversationState, rules: Rules) -> bool:
    return state.learner_share < rules.min_learner_share


def opening_turn(state: ConversationState) -> Turn:
    return Turn(state.member_ids[0], Move.OPEN, state.current_topic)


def wrap_up_turn(state: ConversationState) -> Turn:
    return Turn(next_speaker(state), Move.WRAP_UP, state.current_topic)


def new_topic_turn(state: ConversationState, rules: Rules) -> Turn:
    next_topic = state.topics[state.next_topic_index] if state.topics else None
    return Turn(
        next_speaker(state),
        Move.NEW_TOPIC,
        next_topic,
        brief=learner_needs_more_room(state, rules),
    )


def repeat_turn(state: ConversationState) -> Turn:
    speaker = state.last_member_id or state.member_ids[0]
    return Turn(speaker, Move.REPEAT_QUESTION, state.current_topic)


def turn_after_learner(
    state: ConversationState,
    rules: Rules,
    elapsed_seconds: float,
    wants_repeat: bool = False,
) -> Turn:
    if is_time_to_wrap_up(state, rules, elapsed_seconds):
        return wrap_up_turn(state)
    if wants_repeat:
        return repeat_turn(state)
    if state.learner_turns_on_topic >= rules.learner_turns_per_topic:
        return new_topic_turn(state, rules)

    speaker = next_speaker(state)
    if state.learner_share > rules.max_learner_share:
        addressee = least_heard_member(state, {speaker})
        return Turn(speaker, Move.HAND_OVER, state.current_topic, addressee)
    return Turn(
        speaker,
        Move.ASK_LEARNER,
        state.current_topic,
        brief=learner_needs_more_room(state, rules),
    )


def turn_after_member(
    state: ConversationState, rules: Rules, elapsed_seconds: float
) -> Turn | None:
    if state.wrapped_up or state.last_move != Move.HAND_OVER:
        return None
    if is_time_to_wrap_up(state, rules, elapsed_seconds):
        return wrap_up_turn(state)
    if state.last_addressee_id is None:
        return None
    return Turn(
        state.last_addressee_id,
        Move.ANSWER_COLLEAGUE,
        state.current_topic,
        addressee_id=state.last_member_id,
        brief=learner_needs_more_room(state, rules),
    )


def turn_while_waiting(
    state: ConversationState,
    rules: Rules,
    elapsed_seconds: float,
    silence_seconds: float,
) -> Turn | None:
    if state.wrapped_up:
        return None
    if is_time_to_wrap_up(state, rules, elapsed_seconds):
        return wrap_up_turn(state)
    if silence_seconds < rules.silence_nudge_seconds:
        return None
    if state.nudges >= rules.max_nudges:
        return new_topic_turn(state, rules)
    return Turn(next_speaker(state), Move.NUDGE, state.current_topic, brief=True)
