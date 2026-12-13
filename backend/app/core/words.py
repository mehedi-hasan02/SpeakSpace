import re

WORD_PATTERN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")


def words_in(text: str) -> list[str]:
    return WORD_PATTERN.findall(text)


def count_words(text: str) -> int:
    return len(words_in(text))
