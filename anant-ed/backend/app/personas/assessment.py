"""Eight answers in, two bands out.

Questions 1-4 probe thinking (reasoning preference), 5-8 probe communication.
Each answer is an option index 0-3 where higher = stronger signal. Deliberately
transparent scoring: a judge can recompute it on paper.
"""

from __future__ import annotations

from app.core.errors import ValidationApiError
from app.personas.matrix import Band

ANSWERS_EXPECTED = 8
_MAX_PER_QUESTION = 3


def score_assessment(answers: list[int]) -> tuple[Band, Band]:
    if len(answers) != ANSWERS_EXPECTED:
        raise ValidationApiError(f"Expected {ANSWERS_EXPECTED} answers.")
    if any(not isinstance(a, int) or a < 0 or a > _MAX_PER_QUESTION for a in answers):
        raise ValidationApiError("Each answer must be an option index 0-3.")

    thinking_score = sum(answers[:4])   # 0-12
    comm_score = sum(answers[4:])       # 0-12
    return _band(thinking_score), _band(comm_score)


def _band(score: int) -> Band:
    if score <= 4:
        return Band.LOW
    if score <= 8:
        return Band.MID
    return Band.HIGH
