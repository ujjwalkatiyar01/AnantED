"""Serving — the citation validator. Runs last, always, unconditionally.

Rejects any response whose cited Moment IDs are not members of the authorised
retrieved set. Because it runs AFTER persona conditioning, no rewriting step
can smuggle in an unsupported citation. This is structural enforcement, not a
prompt instruction (05-AGENT-SPEC).
"""

from __future__ import annotations

from app.graph.state import ServingState


def run(state: ServingState) -> ServingState:
    if not state.get("grounded"):
        # refusals cite nothing; force it to stay that way
        state["citations"] = []
        return state

    allowed = {r["moment_id"] for r in state.get("retrieved", [])}
    citations = state.get("citations", [])
    valid = [c for c in citations if c.get("momentId") in allowed]

    if not valid:
        # a grounded answer with zero surviving citations is not publishable
        state["grounded"] = False
        state["answer"] = ""
        state["citations"] = []
        state["refusal_reason"] = "CITATION_REJECTED"
        return state

    if len(valid) != len(citations):
        state.setdefault("warnings", []).append(
            {"code": "CITATION_DROPPED", "message": "a citation outside the retrieved set was removed"}
        )
    state["citations"] = valid
    return state
