"""LangGraph wiring of the same stage functions the runner drives.

Quarantine rule (CLAUDE.md / risk R4): the framework lives only in app/graph/.
Every node is a pure function of (state, ctx); if LangGraph fights us, delete
this file and the runner keeps working — only the generated diagram is lost.

Build with build_ingestion_graph(ctx, door); render the mermaid diagram for
the deck with:  graph.get_graph().draw_mermaid()
"""

from __future__ import annotations

from functools import partial

from app.graph.nodes import (
    s01_prepare, s02_transcribe, s03_read_board, s04_analyze_visual,
    s05_reconcile, s06a_formula_guard, s06b_sense_resolver, s07_translate,
    s08_write_notes, s09_index_chunks, s10_verify_publish,
)
from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.jobs.stages import InputDoor, Stage


def build_ingestion_graph(ctx: StageContext, door: InputDoor):
    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "langgraph is not installed; use app.jobs.runner instead"
        ) from exc

    nodes = {
        Stage.PREPARE: s01_prepare.run,
        Stage.TRANSCRIBE: s02_transcribe.run,
        Stage.READ_BOARD: s03_read_board.run,
        Stage.ANALYZE_VISUAL: s04_analyze_visual.run,
        Stage.RECONCILE: s05_reconcile.run,
        Stage.FORMULA_GUARD: s06a_formula_guard.run,
        Stage.SENSE_RESOLVE: s06b_sense_resolver.run,
        Stage.TRANSLATE: s07_translate.run,
        Stage.WRITE_NOTES: s08_write_notes.run,
        Stage.INDEX_CHUNKS: s09_index_chunks.run,
        Stage.VERIFY_PUBLISH: s10_verify_publish.run,
    }

    graph = StateGraph(IngestionState)
    for stage, fn in nodes.items():
        graph.add_node(stage.value, partial(fn, ctx=ctx))

    if door == InputDoor.VIDEO:
        graph.set_entry_point(Stage.PREPARE.value)
        # concurrency by graph shape: three branches fan out after prepare
        for parallel in (Stage.TRANSCRIBE, Stage.READ_BOARD, Stage.ANALYZE_VISUAL):
            graph.add_edge(Stage.PREPARE.value, parallel.value)
            graph.add_edge(parallel.value, Stage.RECONCILE.value)
        tail_from = Stage.RECONCILE
    elif door == InputDoor.TRANSCRIPT_WITH_BOARDS:
        graph.set_entry_point(Stage.READ_BOARD.value)
        graph.add_edge(Stage.READ_BOARD.value, Stage.ANALYZE_VISUAL.value)
        graph.add_edge(Stage.ANALYZE_VISUAL.value, Stage.RECONCILE.value)
        tail_from = Stage.RECONCILE
    else:
        graph.set_entry_point(Stage.RECONCILE.value)
        tail_from = Stage.RECONCILE

    tail = [Stage.FORMULA_GUARD, Stage.SENSE_RESOLVE, Stage.TRANSLATE,
            Stage.WRITE_NOTES, Stage.INDEX_CHUNKS, Stage.VERIFY_PUBLISH]
    prev = tail_from
    for stage in tail:
        graph.add_edge(prev.value, stage.value)
        prev = stage
    graph.add_edge(prev.value, END)
    return graph.compile()
