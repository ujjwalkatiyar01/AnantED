"""Lecture-scoped retrieval.

The security property lives here: the lecture_id filter is applied BEFORE any
similarity ranking, in the SQL itself. A student's question can never surface
a chunk from a lecture they were not authorized for, because those rows are
never candidates.

On Postgres, ranking is a pgvector cosine ORDER BY against the HNSW index.
On any other dialect (tests), the same lecture-scoped rows are ranked with an
in-Python cosine — identical semantics, no extension needed.
"""

from __future__ import annotations


from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.chunk import KnowledgeChunk
from app.services.embeddings import cosine, embed

TOP_K = 5

#: Vector floor. Deliberately low, because similarity alone does not decide —
#: see the lexical anchor below.
GROUNDING_THRESHOLD = 0.15

#: A chunk this close is accepted on semantic grounds alone. Only a real
#: embedding model reaches here; it is the escape hatch that lets a properly
#: paraphrased question ground without sharing any word with the lecture.
STRONG_MATCH = 0.6

#: Function words carry no topic. They are the reason a question about cricket
#: can out-score a question about trees on bag-of-words similarity — both share
#: "what", "is", "the". One block per supported language.
_STOPWORDS = frozenset(
    """
    a an the and or but if then than that this these those it its is are was were be been being
    do does did done of to in on at from by for with about into over under again further
    what which who whom whose when where why how all any both each few more most other some such
    no nor not only own same so too very can will just should now i you he she we they me him her
    us them my your his their our as also
    का की के को में से पर है हैं था थे और या तो कि यह वह क्या कौन कब कहाँ कैसे क्यों कर करना हो
    এই সেই একটি এবং বা কি কে কখন কোথায় কেন কীভাবে হয় ছিল করা থেকে জন্য সঙ্গে
    चा ची चे ला ने मध्ये आहे आहेत होता होते आणि किंवा काय कोण कधी कुठे कसे का करणे
    ఈ ఆ మరియు లేదా ఏమి ఎవరు ఎప్పుడు ఎక్కడ ఎలా ఎందుకు ఉంది ఉన్నాయి నుండి కోసం తో
    இந்த அந்த மற்றும் அல்லது என்ன யார் எப்போது எங்கே எப்படி ஏன் உள்ளது இருந்து
    في من على إلى عن مع هذا هذه ذلك التي الذي ما ماذا متى أين كيف لماذا هو هي هم كان يكون
    el la los las un una unos unas y o pero si de del al en con por para que como cuando donde
    quien cual es son era eran ser estar este esta ese esa esto eso
    le la les un une des et ou mais si de du au aux en avec par pour que qui quoi comme quand
    ou est sont etait etaient etre avoir ce cette ces cela
    """.split()
)

#: CJK equivalents. These are single characters and short bigrams, so the
#: length filter below cannot exclude them — they are listed explicitly.
_CJK_STOPWORDS = frozenset(
    "的 了 是 在 和 有 我 你 他 她 它 这 那 什么 怎么 为什么 哪里 什 么 "
    "の は を に が と で も か です ます この その あの どの なに なぜ どこ "
    "이 그 저 은 는 을 를 에 와 과 도 무엇 어떻게 왜 어디".split()
)


def content_terms(text: str) -> set[str]:
    """Topic-bearing units: what the text is actually *about*.

    Latin/Indic/Arabic words shorter than 3 characters are dropped as noise.
    CJK units are kept at length 1-2 because that is a whole word there — the
    same length rule would discard every Chinese term.
    """
    from app.services.tokenize import has_cjk, tokens

    out: set[str] = set()
    for token in tokens(text):
        if has_cjk(token):
            if token not in _CJK_STOPWORDS:
                out.add(token)
        elif len(token) > 2 and token not in _STOPWORDS:
            out.add(token)
    return out


@dataclass(frozen=True)
class Retrieved:
    moment_id: str
    chunk_id: str
    content: str
    start_ms: int
    end_ms: int
    source_asset_ids: list[str]
    score: float


async def retrieve(
    db: AsyncSession, lecture_id, question: str, language: str
) -> list[Retrieved]:
    query_vec = embed(question)

    if db.bind is not None and db.bind.dialect.name == "postgresql":
        distance = KnowledgeChunk.embedding.cosine_distance(query_vec)  # type: ignore[attr-defined]
        q = (
            select(KnowledgeChunk, distance.label("distance"))
            .where(KnowledgeChunk.lecture_id == lecture_id)   # scope first, always
            .order_by(distance)
            .limit(TOP_K * 2)
        )
        rows = [(c, 1.0 - float(d)) for c, d in (await db.execute(q)).all()]
    else:
        q = select(KnowledgeChunk).where(KnowledgeChunk.lecture_id == lecture_id)
        chunks = list((await db.execute(q)).scalars())
        rows = [(c, cosine(query_vec, c.embedding)) for c in chunks]
        rows.sort(key=lambda r: r[1], reverse=True)

    preferred = [r for r in rows if r[0].language == language] or rows

    # ── the grounding gate ──────────────────────────────────────────────────
    # Vector similarity alone cannot separate "why is binary search fast?" from
    # "who won the cricket world cup?" — both share function words with the
    # transcript, and an off-topic question can out-score an on-topic one.
    #
    # So a chunk grounds an answer only if it is ALSO lexically anchored: it
    # shares at least one topic-bearing word with the question. A very strong
    # vector match bypasses this, which is how a genuine paraphrase still
    # grounds once a real embedding model is loaded.
    asked = content_terms(question)

    grounded: list[Retrieved] = []
    for chunk, score in preferred:
        if score < GROUNDING_THRESHOLD:
            continue
        anchored = bool(asked & content_terms(chunk.content))
        if not anchored and score < STRONG_MATCH:
            continue
        grounded.append(
            Retrieved(
                moment_id=str(chunk.moment_id),
                chunk_id=str(chunk.id),
                content=chunk.content,
                start_ms=chunk.start_ms,
                end_ms=chunk.end_ms,
                source_asset_ids=list(chunk.source_asset_ids or []),
                score=score,
            )
        )
        if len(grounded) == TOP_K:
            break
    return grounded


async def lecture_covers(db: AsyncSession, lecture_id, limit: int = 6) -> list[str]:
    """Topic labels for the refusal payload — what the lecture DOES cover."""
    from app.db.models.moment import LectureMoment

    q = (
        select(LectureMoment.topic_label)
        .where(LectureMoment.lecture_id == lecture_id, LectureMoment.topic_label.is_not(None))
        .distinct()
        .limit(limit)
    )
    return [r for (r,) in (await db.execute(q)).all() if r]
