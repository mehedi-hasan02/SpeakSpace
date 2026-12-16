import re

WORD_PATTERN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")
SOUTH_ASIAN_LETTERS = "\u0900-\u0963\u0966-\u0dff"
SOUTH_ASIAN_WORD_PATTERN = re.compile(f"[{SOUTH_ASIAN_LETTERS}]+")


def words_in(text: str) -> list[str]:
    return WORD_PATTERN.findall(text)


def count_words(text: str) -> int:
    return len(words_in(text))


def non_english_words_in(text: str) -> list[str]:
    return SOUTH_ASIAN_WORD_PATTERN.findall(text)
