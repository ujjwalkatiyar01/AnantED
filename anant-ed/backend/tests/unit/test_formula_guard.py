"""Guards the claim: the verified badge means something."""

from app.graph.nodes.s06a_formula_guard import (
    canonical,
    freeze,
    restore,
    tokens_intact,
    verify_roundtrip,
)

SENTENCE = "So the time complexity of search is O(log n) in a binary search tree."


def test_freeze_detects_formula_and_terms():
    frozen, spans = freeze(SENTENCE)
    kinds = {s.span_type for s in spans}
    assert "formula" in kinds and "term" in kinds
    assert "O(log n)" not in frozen
    originals = [s.original for s in spans]
    assert "O(log n)" in originals


def test_roundtrip_restores_byte_identical():
    frozen, spans = freeze(SENTENCE)
    fake_translation = f"[hi] {frozen}"  # tokens untouched, words around change
    restored = restore(fake_translation, spans)
    for span in spans:
        assert span.original in restored
    assert verify_roundtrip(SENTENCE, restore(frozen, spans))


def test_deliberate_mismatch_is_caught():
    frozen, spans = freeze(SENTENCE)
    formula = next(s for s in spans if s.span_type == "formula")
    eaten = frozen.replace(formula.token, "")  # the model 'ate' the token
    assert not tokens_intact(eaten, spans)
    duplicated = frozen + " " + formula.token
    assert not tokens_intact(duplicated, spans)


def test_canonicalisation_forgives_whitespace_only():
    assert canonical("O(log  n)") == canonical("O(log n)")
    assert canonical("O(log n)") != canonical("O(log m)")
