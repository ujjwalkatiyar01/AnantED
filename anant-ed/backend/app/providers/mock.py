"""The mock provider: fixtures, no network, no key.

Deterministic on purpose — the whole backend, pipeline and API can be built,
demoed and tested against this with zero credentials. The fixture is the demo
lecture: a 10-minute binary-search-tree lecture whose Moment 9 contains the
ambiguous word "root", a board with a tree diagram, and the formula O(log n).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from app.providers.base import (
    BoardRead,
    Provider,
    Segment,
    SenseChoice,
    VisualFact,
)

# 15 fixture segments ≈ 10 minutes of speech. Segment 10 is the sense moment.
_FIXTURE_SEGMENTS: list[tuple[int, int, str]] = [
    (0, 42000, "Good morning everyone. Today we study the binary search tree, one of the most useful data structures in computer science."),
    (42000, 84000, "A binary tree is a structure where every node has at most two children, a left child and a right child."),
    (84000, 126000, "In a binary search tree, everything smaller than a node goes into its left subtree, and everything larger goes to the right."),
    (126000, 168000, "Let us insert the numbers fifty, thirty and seventy into an empty tree and watch where each one lands."),
    (168000, 210000, "Fifty becomes the first node. Thirty is smaller, so it goes left. Seventy is larger, so it goes right."),
    (210000, 252000, "Now watch what happens when we search for a value. At every node we make one comparison and discard half the tree."),
    (252000, 294000, "This halving is the whole magic. Every step removes about half of the remaining search space."),
    (294000, 336000, "So the time complexity of search is O(log n). I am writing it on the board: T of n equals O of log n."),
    (336000, 378000, "Compare that with a plain list, where in the worst case you check every element, which is O(n)."),
    (378000, 425000, "Let me draw the full tree now so you can see the levels. Count them: with a million nodes you need only about twenty comparisons."),
    (425000, 478000, "To search the tree, always start from the root of the tree, compare the key, and then move left or right."),
    (478000, 520000, "The root here means the topmost node of the tree, where every traversal begins. Not the root of a plant, and not a square root."),
    (520000, 562000, "In-order traversal visits left subtree, then the node, then the right subtree, and gives you the keys in sorted order."),
    (562000, 604000, "If the tree becomes unbalanced it degrades toward a list. Balanced variants like AVL trees fix this, which is next lecture."),
    (604000, 640000, "To recap: a binary search tree keeps order, search is O(log n) when balanced, and every operation starts from the root."),
]

_FIXTURE_BOARDS: dict[int, dict] = {
    # captured_at_ms -> board content
    300000: {
        "text": "Binary Search Tree\nTime Complexity\nT(n) = O(log n)",
        "confidence": 0.91,
        "formula_latex": "O(\\log n)",
        "formula_confidence": 0.88,
        "visual_type": "text",
        "description": "handwritten heading with a boxed complexity formula",
    },
    430000: {
        "text": "root -> 50\nleft subtree: 30, 20, 40\nright subtree: 70, 60, 80\nnode, leaf, parent, child",
        "confidence": 0.87,
        "formula_latex": None,
        "formula_confidence": None,
        "visual_type": "diagram",
        "description": "a branching structure, three levels, each node with two children; the top node is labelled root",
    },
}

# Real Hindi/Bangla/Arabic for the sentences the demo shows on stage; every
# other sentence gets a tagged pseudo-translation. The point of the mock is
# behaviour, not linguistics.
_FIXTURE_TRANSLATIONS: dict[tuple[str, str], str] = {
    ("hi", "To search the tree, always start from the <TERM_01> of the <TERM_02>, compare the key, and then move left or right."):
        "<TERM_02> में search करने के लिए हमेशा <TERM_02> के <TERM_01> से शुरू करें, key compare करें, और फिर left या right जाएँ।",
    ("hi", "So the time complexity of search is <FORMULA_01>. I am writing it on the board: T of n equals O of log n."):
        "इसलिए search की time complexity <FORMULA_01> है। मैं board पर लिख रहा हूँ: T of n equals O of log n.",
}


def _stable_float(seed: str, low: float, high: float) -> float:
    h = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return low + h * (high - low)


class MockProvider(Provider):
    name = "mock"

    async def transcribe(self, audio_path: Path, language: str | None) -> list[Segment]:
        return [
            Segment(start_ms=s, end_ms=e, text=t, confidence=0.93)
            for s, e, t in _FIXTURE_SEGMENTS
        ]

    async def read_board(self, image_paths: list[Path]) -> list[BoardRead]:
        reads: list[BoardRead] = []
        fixtures = list(_FIXTURE_BOARDS.values())
        for i, path in enumerate(image_paths):
            fx = fixtures[i % len(fixtures)]
            reads.append(
                BoardRead(
                    asset_id=str(path),
                    text=fx["text"],
                    confidence=fx["confidence"],
                    formula_latex=fx["formula_latex"],
                    formula_confidence=fx["formula_confidence"],
                )
            )
        return reads

    async def analyze_visual(self, image_path: Path, transcript_hint: str) -> VisualFact:
        # the diagram fixture when the hint mentions trees, else generic text
        if any(w in transcript_hint.lower() for w in ("tree", "root", "node")):
            fx = _FIXTURE_BOARDS[430000]
        else:
            fx = _FIXTURE_BOARDS[300000]
        return VisualFact(
            asset_id=str(image_path),
            visual_type=fx["visual_type"],
            description=fx["description"],
            confidence=0.9,
        )

    async def translate(self, text: str, source: str, target: str) -> str:
        if target == source:
            return text
        exact = _FIXTURE_TRANSLATIONS.get((target, text))
        if exact:
            return exact
        # tagged pseudo-translation: tokens survive untouched, which is the
        # property every downstream test actually depends on
        return f"[{target}] {text}"

    async def resolve_sense(
        self, term, candidates, transcript_context, board_text, visual_type, target_language
    ) -> SenseChoice:
        return SenseChoice(
            term=term,
            chosen_sense=f"computing sense of '{term}' (mock LLM path)",
            keep_source_term=True,
            rejected=candidates,
            evidence="mock: transcript context matched the computing register",
            confidence=_stable_float(term, 0.72, 0.9),
        )

    async def write_notes(self, moments: list[dict], language: str, directive: str) -> dict:
        topics = []
        moment_ids = [m["id"] for m in moments]
        for m in moments:
            label = m.get("topic_label") or (m.get("original_transcript", "")[:40] + "…")
            takeaway = m.get("key_takeaway") or m.get("original_transcript", "")[:120]
            topics.append({"topic": label, "points": [takeaway], "sourceMomentIds": [m["id"]]})
        return {
            "overview": f"({language}) This lecture introduces the binary search tree: "
                        "its ordering rule, how search discards half the tree per step, "
                        "and why that makes search O(log n).",
            "topic_wise_key_points": topics,
            "glossary": [],
            "recap": f"({language}) A BST keeps order; search starts at the root and "
                     "halves the space each comparison.",
            "source_moment_ids": moment_ids,
        }

    async def answer(self, question: str, evidence: list[dict], language: str, directive: str) -> dict:
        if not evidence:
            return {"answer": "", "cited_moment_ids": []}
        top = evidence[0]
        snippet = top.get("content", "")[:180]
        return {
            "answer": f"({language}) Based on the lecture: {snippet}",
            "cited_moment_ids": [e["moment_id"] for e in evidence[:2]],
        }

    async def healthcheck(self) -> dict:
        return {"provider": "mock", "ok": True, "models": {}}
