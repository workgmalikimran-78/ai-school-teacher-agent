import re

# Rough mapping from the app's "Grade N" strings to an expected Flesch-Kincaid grade level.
_GRADE_PATTERN = re.compile(r"(\d+)")


def parse_target_grade(grade_level: str) -> int | None:
    match = _GRADE_PATTERN.search(grade_level)
    return int(match.group(1)) if match else None


def _count_syllables(word: str) -> int:
    word = word.lower().strip(".,!?;:\"'()")
    if not word:
        return 0
    groups = re.findall(r"[aeiouy]+", word)
    count = len(groups)
    if word.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def estimate_reading_grade_level(text: str) -> float | None:
    """A simplified Flesch-Kincaid grade-level estimate — deterministic, no external dependency, and a
    reasonable *approximate* signal, not a precise one. Returns `None` when there isn't enough text
    (fewer than one full sentence/word) to produce a meaningful estimate.
    """
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    words = re.findall(r"[A-Za-z']+", text)

    if not sentences or not words:
        return None

    syllables = sum(_count_syllables(word) for word in words)
    words_per_sentence = len(words) / len(sentences)
    syllables_per_word = syllables / len(words)

    grade_level = 0.39 * words_per_sentence + 11.8 * syllables_per_word - 15.59
    return max(grade_level, 0.0)
