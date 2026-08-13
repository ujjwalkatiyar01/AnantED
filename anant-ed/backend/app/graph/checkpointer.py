"""Checkpointing seam.

The runner checkpoints the full IngestionState to
data/lectures/{id}/checkpoint.json after every stage, and stage progress to
processing_runs.stage_states — both keyed by lecture_id as the thread id.
Resume reads the checkpoint and skips completed stages.

When the LangGraph path is used with Postgres, swap this for
langgraph.checkpoint.postgres.PostgresSaver with the same thread key. The
file-based checkpoint stays the source of truth for the retry endpoint either
way, because it works with zero extra infrastructure.
"""

from app.jobs.runner import load_checkpoint, save_checkpoint  # re-export

__all__ = ["load_checkpoint", "save_checkpoint"]
