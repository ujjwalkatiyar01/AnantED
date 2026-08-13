"""The nine learner personas.

Marks x Thinking is a 3x3 lookup. Communication is a delivery modifier and never
changes which cell a student lands in. This is deterministic on purpose: a
persona must never be guessed by a model.
"""

from __future__ import annotations

from enum import StrEnum


class Band(StrEnum):
    LOW = "low"
    MID = "mid"
    HIGH = "high"


class Persona(StrEnum):
    HIDDEN_GEM = "hidden_gem"
    QUIET_ANALYST = "quiet_analyst"
    SILENT_TOPPER = "silent_topper"
    SLOW_STARTER = "slow_starter"
    STEADY_MIDDLE = "steady_middle"
    CONSISTENT_PERFORMER = "consistent_performer"
    NEEDS_SUPPORT = "needs_support"
    EFFORT_GAP = "effort_gap"
    RATTA_MASTER = "ratta_master"


#: (marks_band, thinking_band) -> persona
MATRIX: dict[tuple[Band, Band], Persona] = {
    (Band.LOW, Band.HIGH): Persona.HIDDEN_GEM,
    (Band.MID, Band.HIGH): Persona.QUIET_ANALYST,
    (Band.HIGH, Band.HIGH): Persona.SILENT_TOPPER,
    (Band.LOW, Band.MID): Persona.SLOW_STARTER,
    (Band.MID, Band.MID): Persona.STEADY_MIDDLE,
    (Band.HIGH, Band.MID): Persona.CONSISTENT_PERFORMER,
    (Band.LOW, Band.LOW): Persona.NEEDS_SUPPORT,
    (Band.MID, Band.LOW): Persona.EFFORT_GAP,
    (Band.HIGH, Band.LOW): Persona.RATTA_MASTER,
}

#: Marks thresholds. These also drive the Below Avg / Average / Topper label.
MARKS_LOW_CEILING = 50
MARKS_MID_CEILING = 75


def marks_band(marks: int) -> Band:
    if marks < MARKS_LOW_CEILING:
        return Band.LOW
    if marks < MARKS_MID_CEILING:
        return Band.MID
    return Band.HIGH


def resolve(marks: int, thinking: Band) -> Persona:
    """Return the persona for a student. Total function: every cell is defined."""
    return MATRIX[(marks_band(marks), thinking)]


#: Used when a student has no assessment yet. Never block on missing profile data.
DEFAULT_PERSONA = Persona.STEADY_MIDDLE
