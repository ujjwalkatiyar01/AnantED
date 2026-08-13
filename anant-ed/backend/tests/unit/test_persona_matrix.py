"""Guards the claim: no undefined student. All nine cells + boundary marks."""

import pytest

from app.personas.assessment import score_assessment
from app.personas.matrix import MATRIX, Band, Persona, marks_band, resolve


def test_all_nine_cells_defined():
    personas = set()
    for marks_b in Band:
        for thinking in Band:
            personas.add(MATRIX[(marks_b, thinking)])
    assert len(personas) == 9  # nine distinct personas, no All-Rounder


@pytest.mark.parametrize("marks,expected", [
    (0, Band.LOW), (49, Band.LOW),
    (50, Band.MID), (74, Band.MID),
    (75, Band.HIGH), (100, Band.HIGH),
])
def test_boundary_marks(marks, expected):
    assert marks_band(marks) == expected


def test_known_cells():
    assert resolve(42, Band.HIGH) == Persona.HIDDEN_GEM      # Ravi
    assert resolve(81, Band.HIGH) == Persona.SILENT_TOPPER   # Anjali
    assert resolve(88, Band.LOW) == Persona.RATTA_MASTER


def test_assessment_bands():
    # 4 questions x 0-3 => 0-12, split into LOW 0-4, MID 5-8, HIGH 9-12
    thinking, comm = score_assessment([3, 3, 3, 3, 0, 0, 0, 0])
    assert thinking == Band.HIGH and comm == Band.LOW
    thinking, comm = score_assessment([2, 2, 2, 2, 2, 2, 2, 2])
    assert thinking == Band.MID and comm == Band.MID


def test_assessment_band_boundaries():
    """Every student lands in exactly one band; no score is undefined."""
    assert score_assessment([1, 1, 1, 1] + [0, 0, 0, 0])[0] == Band.LOW    # 4
    assert score_assessment([2, 1, 1, 1] + [0, 0, 0, 0])[0] == Band.MID    # 5
    assert score_assessment([2, 2, 2, 2] + [0, 0, 0, 0])[0] == Band.MID    # 8
    assert score_assessment([3, 2, 2, 2] + [0, 0, 0, 0])[0] == Band.HIGH   # 9
