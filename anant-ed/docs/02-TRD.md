# 02 — Technical Requirements Document

**Product:** AnantED
**Reads with:** [01-PRD.md](01-PRD.md) — this document assumes its decisions and does not restate them.

---

## 1. Architecture in one view

Two graphs, one database. Everything expensive happens once, in the first graph. Everything a student does is served from what that graph already stored.

```
                        TEACHER
                           │  uploads one file. Nothing else, ever.
                           ▼
        ┌──────────────────────────────────────────────┐
        │  FastAPI  ·  validate → persist → start job   │
        │  returns a lecture id in under 3 seconds      │
        └───────────────────────┬──────────────────────┘
                                ▼
        ┌──────────────────────────────────────────────┐
        │  GRAPH A — INGESTION   (LangGraph, once)      │
        │  11 stages, checkpointed after every one      │
        │  publishes itself on verification             │
        └───────────────────────┬──────────────────────┘
                                ▼
        ┌──────────────────────────────────────────────┐
        │  PostgreSQL + pgvector                        │
        │  moments · translations · senses · formulas   │
        │  notes · chunks · citations                   │
        └───────────────────────┬──────────────────────┘
                                ▼
        ┌──────────────────────────────────────────────┐
        │  GRAPH B — SERVING     (LangGraph, per ask)   │
        │  intent router → one node → persona → verify  │
        └───────────────────────┬──────────────────────┘
                                ▼
                        STUDENT  ·  Next.js
```

**Why two graphs.** Ingestion is expensive, slow, and runs once per lecture. Serving is cheap, fast, and runs on every tap. Collapsing them means re-running transcription to answer a question. Separating them is what makes the student experience instant.

---

## 2. Graph A — ingestion

### 2.1 Stages

Canonical names live in `app/jobs/stages.py`. Nothing may invent a stage name outside that file.

| # | Stage | Does | Library / provider | Key |
|---|---|---|---|---|
| 1 | `prepare` | extract audio; capture full-resolution frames **at scene changes**, not intervals | ffmpeg | none |
| 2 | `transcribe` | audio → timestamped segments | faster-whisper (or Gemini) | none by default |
| 3 | `read_board` | frames → text, LaTeX, confidence | EasyOCR + pix2tex | none |
| 4 | `analyze_visual` | frames → figure type and structure | Gemini, or local heuristic | optional |
| 5 | `reconcile` | segments ⋈ board states → Moments | deterministic overlap + optional labeller | none |
| 6a | `formula_guard` | detect and freeze protected spans | regex + curated lexicon | none |
| 6b | `sense_resolve` | decide ambiguous terms from board evidence; lock lecture-wide | lexicon + LLM, or rules-only | optional |
| 7 | `translate` | ×4 with spans restored byte-identically | NLLB-200 / LibreTranslate | none |
| 8 | `write_notes` | per language, per persona archetype | LLM, template fallback | optional |
| 9 | `index_chunks` | chunk + embed into pgvector | sentence-transformers | none |
| 10 | `verify_publish` | formula diff, citation check → READY / PARTIAL | deterministic | none |

Stages 2, 3 and 4 run **concurrently** after `prepare`; `reconcile` waits for all three. Concurrency is expressed by graph shape, not threading code.

### 2.2 Which stages each door runs

| Door | Skips | Delivers |
|---|---|---|
| A · video | — | 7 of 7 requirements |
| B · transcript | 1, 2, 3, 4 | 4 of 7 |
| C · transcript + boards | 1, 2 | 6 of 7 |

Skipped stages set capability flags (`has_board`, `has_visuals`, `has_timestamps`) so the UI hides tabs it cannot fill rather than showing empty ones.

### 2.3 Checkpointing

State is written to Postgres after every stage, keyed by `lecture_id` as the thread id. Re-invoking a failed run resumes at the failed stage. Transcription is never repeated because translation ran out of quota.

Every provider response is additionally cached to `data/lectures/{id}/raw/`. Re-running a stage never re-hits a paid or rate-limited API — on a free tier this is the difference between a working demo and a throttled one.

### 2.4 Publication is automatic, and happens twice

There is no approval step and no publish endpoint. The pipeline publishes itself, at two points.

**First, at `reconcile` (stage 05).** The moment Moments exist, the lecture is set to `PARTIAL` and `published_at` is written. Students can open it roughly two minutes after upload and get the source transcript, the timeline, the board images and the player. Every stage after this adds to a lecture people are already reading.

**Then at `verify_publish` (stage 10),** which writes the terminal status:

- **READY** — all core outputs present and verified
- **PARTIAL** — usable core, some enrichment missing; already visible to students, with the gaps named
- **FAILED** — no usable artefact; nothing published

Formula mismatch does not fail the lecture. It withholds the affected item and publishes the rest.

---

## 3. Graph B — serving

### 3.1 The router

```
request ──▶ intent router ──┬──▶ notes
                            ├──▶ explain_concept
                            ├──▶ explain_visual
                            ├──▶ formula
                            ├──▶ glossary
                            └──▶ tutor (grounded Q&A)
                                    │
                            persona_adapter
                                    │
                          citation_validator   ← always, unconditionally
                                    │
                                 response
```

**Hybrid intent resolution.** When the request comes from a UI control, the intent is passed as a literal — deterministic, free, cannot misfire on stage. Only free-text chat goes through an LLM classifier, and it falls back to `tutor` on low confidence. Never route a tap through a model.

**One request wakes one node.** A student asking for notes does not trigger translation, retrieval or vision.

### 3.2 The two mandatory tail nodes

`persona_adapter` conditions wording using the directive for that student's persona. It receives already-generated grounded content and may rewrite tone, depth, ordering and scaffolding.

`citation_validator` runs after it and is not skippable. It rejects any response whose cited Moment IDs are not in the authorised retrieved set, and any substantive claim without support. Because it runs last, persona conditioning cannot smuggle in an unsupported statement.

---

## 4. Provider abstraction

Only five jobs need a model: labelling a Moment's topic, resolving an ambiguous sense, understanding a diagram, writing notes, and answering a question. Everything else is deterministic code and lives in `app/services/`. See [05-AGENT-SPEC.md](05-AGENT-SPEC.md) for the full list of what must never become an agent.

```
MODEL_PROVIDER=mock     fixtures, no network, no key   → frontend builds against this
MODEL_PROVIDER=local    whisper + easyocr + pix2tex + nllb + sentence-transformers
MODEL_PROVIDER=gemini   one key; upgrades the four judgment jobs
```

One interface (`app/providers/base.py`), one registry, no direct imports anywhere else. Swapping is a config line.

**Key budget: at most one.** Nine of eleven stages need no key at all, including the entire trust layer — Formula Guard, reconciliation, verification and retrieval never touch a network. With zero keys the product still runs; diagram explanation degrades to an OCR summary and notes become template-filled. One Gemini key buys those back.

Model ids are never copied from documentation. They are enumerated from the live key and pinned in `.env`.

---

## 5. Stack

| Layer | Choice | Reason |
|---|---|---|
| Frontend | Next.js 14 App Router, TypeScript, Tailwind, shadcn/ui | one codebase for teacher desktop and student mobile |
| Formula rendering | KaTeX | deterministic, offline, LTR inside RTL |
| i18n | next-intl + Noto Devanagari / Bengali / Arabic | the UI itself is translated, not only the content |
| Backend | Python 3.11, FastAPI, Pydantic v2 | typed boundaries at every stage |
| Orchestration | LangGraph | typed state, conditional edges, checkpointing, generated diagram |
| ORM | SQLAlchemy 2 + Alembic | migrations from day one |
| Data | PostgreSQL 15 + pgvector | records and retrieval in one transaction |
| Media | ffmpeg | audio extraction and scene detection |
| Storage | adapter: local → R2 → Supabase | local for the demo so nothing depends on a network |

**Apple Silicon note.** EasyOCR, not PaddleOCR — PaddleOCR on Mac ARM is an install fight. Whisper `small`, not `medium`. Models are downloaded once via `scripts/download_models.py`, never on venue wifi.

---

## 6. Non-functional requirements

### 6.1 Latency

- Upload returns a lecture id in **under 3 seconds**. Processing is always background.
- A 10-minute lecture reaches transcript + Moments in **2–4 minutes**; translation and notes follow.
- Warm student request: **under 2 seconds** for notes, **under 8 seconds** for a grounded answer.
- Progress is reported as counts ("14 of 19 boards"), never as a synthetic percentage.

### 6.2 Degradation

Every optional capability has a defined fallback, and every fallback reduces content rather than corrupting it.

| Failure | Behaviour |
|---|---|
| Board unreadable | transcript, timeline, notes still publish; board tab explains the gap |
| Vision provider down | deterministic OCR-based summary, marked degraded |
| Translation fails | source language shown, lecture marked PARTIAL |
| Formula diff mismatch | item withheld, source shown, flag recorded |
| Sense unresolved | term left in source language with a note |
| Retrieval finds nothing | refusal with what the lecture *does* cover |

### 6.3 Scale boundary — stated, not hidden

Single FastAPI service with LangGraph background execution. No distributed queue, no parallel GPU scheduling, no diarization, no streaming. Post-MVP this becomes Celery or RQ with separate CPU-OCR and GPU-STT workers. Saying this plainly is stronger than being asked.

### 6.4 Observability

JSON logs carrying `request_id`, `lecture_id`, stage, agent, provider, elapsed ms, fallback taken, and error code. Never logged: tokens, secrets, signed URLs, media, or full question text. `/health` reports ffmpeg presence, active provider, model availability and database reachability — so a failing demo is diagnosed in one request.

---

## 7. Deployment

1. `docker compose up -d db` → Postgres with pgvector
2. `alembic upgrade head` → schema
3. `python scripts/download_models.py` → **day one, not demo day**
4. `python scripts/seed_db.py` → teacher, 12 students, enrollments
5. `python scripts/load_demo_lecture.py` → pre-process the demo lecture so the stage demo is instant
6. `uvicorn app.main:app` and `npm run dev`

**Demo rule:** the demo lecture is processed and stored before the presentation. Live upload is shown with a 2-minute clip, as proof the pipeline runs — never as the thing the presentation depends on.

---

## 8. Testing

Correctness tests that must exist, because each guards a claim made to judges:

| Test | Guards |
|---|---|
| `test_formula_guard` round-trip and deliberate mismatch | the verified badge means something |
| `test_sense_resolver` — board evidence selects the computing sense | the differentiator |
| `test_persona_matrix` — all nine cells, boundary marks 49/50/74/75 | no undefined student |
| `test_reconcile` — segment ⋈ board alignment | the Moment is correct |
| `test_qa_scoped` — retrieval never crosses `lecture_id` | no cross-class leakage |
| `test_qa_refuses` — out-of-lecture question yields refusal | honesty |
| `test_resume_after_failure` — kill at stage 7, resume at 7 | checkpointing works |
| `test_enrollment_access` — student cannot open another class | access control |
