import re

WORD_PATTERN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")
SOUTH_ASIAN_WORD_PATTERN = re.compile(r"[\u0900-\u0dff]+")


def words_in(text: str) -> list[str]:
    return WORD_PATTERN.findall(text)


def count_words(text: str) -> int:
    return len(words_in(text))


def non_english_words_in(text: str) -> list[str]:
    return SOUTH_ASIAN_WORD_PATTERN.findall(text)
