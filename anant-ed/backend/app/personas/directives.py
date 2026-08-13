"""Teaching directives, one per persona.

A directive shapes HOW content is delivered — tone, depth, ordering,
scaffolding. It can never add facts: persona conditioning runs before the
citation validator, which rejects any claim without support. The persona label
itself never travels to the student (07-SECURITY §6).

`comm_band` is a delivery modifier stacked on top; it never changes the cell.
"""

from __future__ import annotations

from app.personas.matrix import Persona

NEUTRAL = "neutral"

DIRECTIVES: dict[str, str] = {
    Persona.HIDDEN_GEM: (
        "This learner reasons well but their marks lag their thinking. Lead with the "
        "why, keep the challenge high, and skip remedial repetition. Point at the "
        "underlying pattern first, then the procedure."
    ),
    Persona.QUIET_ANALYST: (
        "Strong reasoning, steady marks. Give compact, precise explanations with the "
        "logic chain visible. Prefer one worked derivation over three examples."
    ),
    Persona.SILENT_TOPPER: (
        "Top marks, top reasoning. Be terse. State the idea, the edge cases, and one "
        "extension question. Never pad."
    ),
    Persona.SLOW_STARTER: (
        "Average reasoning, low marks so far. Build up in small verified steps, one "
        "idea per step, and restate the previous step before each new one. Celebrate "
        "the checkpoint, not the finish line."
    ),
    Persona.STEADY_MIDDLE: (
        "Balanced learner. Standard structure: what it is, why it matters, one "
        "example, one common mistake."
    ),
    Persona.CONSISTENT_PERFORMER: (
        "High marks through steady work. Keep the structure they rely on, then add "
        "one deeper connection per topic so effort keeps compounding."
    ),
    Persona.NEEDS_SUPPORT: (
        "Struggling on both axes. Shortest possible sentences. Concrete everyday "
        "analogies before any terminology. Repeat the core takeaway at the start and "
        "the end. Never stack two new ideas in one paragraph."
    ),
    Persona.EFFORT_GAP: (
        "Capable of average marks but under-practising. Make every point actionable: "
        "each key point ends with a tiny do-this-now task. Short sections, visible "
        "progress."
    ),
    Persona.RATTA_MASTER: (
        "High marks through memorisation, weak conceptual reasoning. For every fact "
        "they would memorise, force the why: pair each formula with the question it "
        "answers, and add one 'what breaks if' probe per topic."
    ),
    NEUTRAL: (
        "Explain clearly for a general student: definition, purpose, one example."
    ),
}

COMM_MODIFIERS: dict[str, str] = {
    "low": "Prefer written lists and diagrams over prose; avoid rhetorical questions.",
    "mid": "",
    "high": "Conversational tone is fine; invite them to explain it back in one line.",
}


def directive_for(persona: str | None, comm_band: str | None) -> str:
    base = DIRECTIVES.get(persona or "", DIRECTIVES[NEUTRAL])
    modifier = COMM_MODIFIERS.get(comm_band or "mid", "")
    return f"{base} {modifier}".strip()
