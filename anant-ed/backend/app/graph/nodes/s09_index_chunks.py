"""Stage 09 — index_chunks. One chunk per (moment, language) into pgvector.
Source text always; translated text where a translation exists."""

from __future__ import annotations

import uuid

from app.db.models.chunk import KnowledgeChunk
from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.services.embeddings import embed


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    moments = state.get("moments", [])
    source = state.get("source_language", "en")
    translations = state.get("translations", {})

    count = 0
    async with ctx.sessionmaker() as db:
        for moment in moments:
            texts: list[tuple[str, str]] = [(source, moment["original_transcript"])]
            for lang, items in translations.items():
                for t in items:
                    if t["moment_id"] == moment["id"]:
                        texts.append((lang, t["text"]))

            for lang, text in texts:
                content = text
                if moment.get("ocr_text"):
                    content = f"{text}\n[board] {moment['ocr_text']}"
                db.add(KnowledgeChunk(
                    lecture_id=uuid.UUID(state["lecture_id"]),
                    moment_id=uuid.UUID(moment["id"]),
                    language=lang,
                    chunk_index=0,
                    content=content,
                    start_ms=moment["start_ms"],
                    end_ms=moment["end_ms"],
                    source_asset_ids=moment.get("asset_ids", []),
                    embedding=embed(content),
                ))
                count += 1
        await db.commit()

    return {"chunk_count": count}
