import re

MAX_REQUEST_WORDS = 12

NOT_UNDERSTOOD = (
    r"\b(do|did|could|can) not (understand|catch|hear|follow|get) "
    r"(you|it|that|this|the question|your question|what you)\b"
)

REQUEST_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"\brepeat\b",
        r"\bsay (that |it |this )?again\b",
        r"\bcome again\b",
        r"\bpardon\b",
        r"\bone more time\b",
        r"\bwhat do you mean\b",
        r"\bwhat (was|is) the question\b",
        r"\bwhat did you (say|ask)\b",
        NOT_UNDERSTOOD,
        r"\b(do|did|could|can) not (understand|catch|hear|follow)$",
        r"^(sorry|what|huh)( what)?$",
        r"আবার বল",
        r"বুঝিনি",
        r"বুঝি নাই",
        r"বুঝলাম না",
        r"কী বলল",
        r"কি বলল",
    )
)


CONTRACTIONS = (
    ("can't", "can not"),
    ("cannot", "can not"),
    ("won't", "will not"),
    ("n't", " not"),
)


def normalized(text: str) -> str:
    text = text.lower().replace("’", "'")
    for short, full in CONTRACTIONS:
        text = text.replace(short, full)
    return " ".join(re.sub(r"[^a-z0-9'ঀ-৿ ]+", " ", text).split())


def is_repeat_request(text: str) -> bool:
    words = normalized(text)
    if not words or len(words.split()) > MAX_REQUEST_WORDS:
        return False
    return any(pattern.search(words) for pattern in REQUEST_PATTERNS)
