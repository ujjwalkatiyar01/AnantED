"""Serving — the Tutor. Grounded Q&A, stateless by design.

Retrieval is lecture-scoped in SQL before similarity (services/retrieval).
No evidence above threshold → refusal with what the lecture DOES cover, as a
200. The provider only ever sees delimited evidence, never raw authority.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.graph.state import ServingState
from app.providers.base import Provider, ProviderUnavailable
from app.services.retrieval import lecture_covers, retrieve

#: The refusal is the product's honesty guarantee, so it must exist in every
#: supported language — falling back to English here would mean the one
#: sentence a student most needs to understand is the one they cannot read.
REFUSALS = {
    "en": "This lecture does not answer that.",
    "hi": "इस lecture में इसका उत्तर नहीं है।",
    "bn": "এই lecture-এ এর উত্তর নেই।",
    "mr": "या lecture मध्ये याचे उत्तर नाही.",
    "gu": "આ lecture માં તેનો જવાબ નથી.",
    "te": "ఈ lecture లో దీనికి సమాధానం లేదు.",
    "ta": "இந்த lecture இல் இதற்கு விடை இல்லை.",
    "pa": "ਇਸ lecture ਵਿੱਚ ਇਸਦਾ ਜਵਾਬ ਨਹੀਂ ਹੈ.",
    "ar": "هذه المحاضرة لا تجيب على هذا السؤال.",
    "zh": "本节课没有讲到这个问题。",
    "ja": "この講義では、その質問には答えていません。",
    "ko": "이 강의에는 그 질문에 대한 답이 없습니다.",
    "es": "Esta clase no responde a eso.",
    "fr": "Ce cours ne répond pas à cette question.",
}


async def run(state: ServingState, db: AsyncSession, provider: Provider) -> ServingState:
    lecture_id = state["lecture_id"]
    language = state.get("language", "en")
    question = state.get("question") or ""

    retrieved = await retrieve(db, lecture_id, question, language)
    state["retrieved"] = [r.__dict__ for r in retrieved]

    if not retrieved:
        state["grounded"] = False
        state["answer"] = REFUSALS.get(language, REFUSALS["en"])
        state["citations"] = []
        state["refusal_reason"] = "NO_SUFFICIENT_EVIDENCE"
        state["lecture_covers"] = await lecture_covers(db, lecture_id)  # type: ignore[typeddict-unknown-key]
        return state

    evidence = [
        {"moment_id": r.moment_id, "content": r.content,
         "start_ms": r.start_ms, "end_ms": r.end_ms}
        for r in retrieved
    ]
    try:
        result = await provider.answer(question, evidence, language, state.get("directive", ""))
    except ProviderUnavailable:
        # degrade to extractive: quote the top evidence rather than generate
        result = {
            "answer": f"{evidence[0]['content'][:240]}",
            "cited_moment_ids": [evidence[0]["moment_id"]],
        }

    if not result.get("answer"):
        state["grounded"] = False
        state["answer"] = REFUSALS.get(language, REFUSALS["en"])
        state["citations"] = []
        state["refusal_reason"] = "NO_SUFFICIENT_EVIDENCE"
        state["lecture_covers"] = await lecture_covers(db, lecture_id)  # type: ignore[typeddict-unknown-key]
        return state

    by_id = {r.moment_id: r for r in retrieved}
    state["grounded"] = True
    state["answer"] = result["answer"]
    state["citations"] = [
        {
            "momentId": mid,
            "startMs": by_id[mid].start_ms,
            "endMs": by_id[mid].end_ms,
            "transcriptSnippet": by_id[mid].content[:160],
            "assetId": (by_id[mid].source_asset_ids or [None])[0],
        }
        for mid in result.get("cited_moment_ids", [])
        if mid in by_id  # anything else is dropped here and re-checked by the validator
    ]
    state["refusal_reason"] = None
    return state
