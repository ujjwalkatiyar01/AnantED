"""Guards the differentiator: board evidence selects the computing sense."""

from app.lexicon.ambiguous_terms import evidence_match, load_lexicon


def test_lexicon_loads_demo_terms():
    lex = load_lexicon()
    for term in ("root", "tree", "key", "stack"):
        assert term in lex, f"demo term '{term}' missing from lexicon"


def test_board_evidence_selects_computing_sense():
    lex = load_lexicon()
    board = "root -> 50\nleft subtree: 30\nnode, leaf, parent, child"
    assert evidence_match(lex["root"], board) is not None


def test_no_evidence_no_match():
    lex = load_lexicon()
    board = "Photosynthesis converts light into chemical energy"
    assert evidence_match(lex["root"], board) is None


def test_rejected_alternatives_carry_the_plant_root():
    lex = load_lexicon()
    assert any("जड़" in r for r in lex["root"].rejected.get("hi", []))
