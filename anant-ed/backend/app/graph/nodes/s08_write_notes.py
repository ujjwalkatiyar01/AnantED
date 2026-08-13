"""Stage 08 — write_notes. Neutral notes per language at ingest; persona
conditioning happens at serve time (persona_adapter) and is cached per
(lecture, language, persona). Every section must trace to moment ids."""

from __future__ import annotations

import uuid

from app.db.models.note import Note
from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.personas.directives import DIRECTIVES, NEUTRAL
from app.providers.base import ProviderUnavailable


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    moments = state.get("moments", [])
    languages = state.get("target_languages", []) or [state.get("source_language", "en")]
    glossary = [
        {
            "term": d["term"],
            "meaning": d["chosen_sense"],
            "keptInEnglish": d["keep_source_term"],
            "evidence": d["evidence"],
        }
        for d in state.get("sense_decisions", [])
        if d.get("resolved")
    ]

    notes_out: dict[str, dict] = {}
    warnings: list[dict] = []
    moment_ids = [m["id"] for m in moments]

    async with ctx.sessionmaker() as db:
        for lang in languages:
            payload = {"lang": lang, "moments": moment_ids}
            cached = ctx.cache.get("write_notes", payload)
            if cached is not None:
                data = cached
            else:
                try:
                    data = await ctx.provider.write_notes(moments, lang, DIRECTIVES[NEUTRAL])
                except ProviderUnavailable:
                    # template fallback: notes degrade, never disappear silently
                    data = {
                        "overview": "Auto-assembled from the transcript (template mode).",
                        "topic_wise_key_points": [
                            {"topic": m.get("topic_label") or f"Part {m['sequence_no'] + 1}",
                             "points": [m.get("key_takeaway") or ""],
                             "sourceMomentIds": [m["id"]]}
                            for m in moments
                        ],
                        "glossary": [],
                        "recap": moments[-1].get("key_takeaway", "") if moments else "",
                    }
                    warnings.append({"code": "NOTES_TEMPLATE", "message": f"{lang} notes are template-filled"})
                ctx.cache.put("write_notes", payload, data)

            data["glossary"] = glossary  # sense decisions are authoritative
            db.add(Note(
                lecture_id=uuid.UUID(state["lecture_id"]),
                language=lang,
                persona=NEUTRAL,
                overview=data.get("overview", ""),
                topic_wise_key_points=data.get("topic_wise_key_points", []),
                glossary=glossary,
                recap=data.get("recap", ""),
                source_moment_ids=moment_ids,
            ))
            notes_out[lang] = data
        await db.commit()

    return {"notes": notes_out, "warnings": warnings}
