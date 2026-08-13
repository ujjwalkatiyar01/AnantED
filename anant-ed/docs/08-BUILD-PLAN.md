# 08 — Build Plan

**24 hours · four people · Apple Silicon**
Team: Ujjwal Katiyar (lead), Yashi Savita, Vipul Tiwari, Ishan Singh Bhadoria

The repository is already scaffolded — roughly 250 files, 73 directories. **This plan fills those files. It does not invent a new structure.**

---

## Hour 0 — before anyone writes a line

These have long lead times and nothing else can recover from starting them late. **All four people, in parallel, first 90 minutes.** Leaving any of them until hour 12 is the single most common way this build fails.

| # | Task | Owner | Why it cannot wait |
|---|---|---|---|
| 1 | `python scripts/download_models.py` | Ujjwal | Several GB — whisper `small`, EasyOCR, NLLB-200-distilled, pix2tex, sentence-transformers. **Start this first and let it run in the background while you do everything else.** Downloading on venue wifi at hour 18 is how teams lose. |
| 2 | Source and clip the demo lecture | Yashi | Must contain a handwritten formula, a diagram, clear English, one speaker, a legible board. NPTEL or MIT OCW, openly licensed. Clip 8–12 min with `ffmpeg -c copy`. Record the attribution in `sample_data/attribution.md`. Also export the SRT. |
| 3 | `docker compose up -d db` and verify pgvector | Vipul | `CREATE EXTENSION vector;` must actually succeed on this machine. Find out now, not at hour 6. |
| 4 | Verify `ffmpeg` and `ffprobe`; Python 3.11; Node ≥18 | Ishan | System Python may be 3.9. `brew install python@3.11` takes time. |
| 5 | Write mock fixtures into `sample_data/fixtures/` | Ishan | **This unblocks the entire frontend.** Realistic Moments, translations, sense decisions, notes and a Q&A response so the UI can be built before any pipeline exists. |
| 6 | `git init` inside `anant-ed/` | Ujjwal | The home directory is itself a git repo. Without this the project lands in the wrong history. |

**Gate 0 (hour 1.5):** models downloading or done · demo clip playable · `psql` reachable with the vector extension · `ffmpeg -version` works · fixtures committed · repo has its own git history.

If item 2 fails — no suitable lecture found — fall back to recording a 10-minute lecture yourselves on a phone, tripod-mounted close to a whiteboard. Do not spend more than 90 minutes searching.

---

## The four streams

Designed so nobody blocks anybody. The mock provider exists specifically so the frontend never waits on the backend.

| Stream | Owner | Territory |
|---|---|---|
| **A — Foundation & Pipeline Front** | Ujjwal | schema, migrations, auth, enrollment, storage, upload, stages 01–05 |
| **B — Pipeline Back & Serving** | Vipul | stages 06a–10, retrieval, serving graph, the five agents |
| **C — Frontend** | Yashi | both portals, all screens, i18n, RTL, KaTeX, evidence cards |
| **D — Providers, Data, Proof** | Ishan | provider adapters, seeds, demo lecture processing, tests, the deck |

Contracts are frozen at hour 0 by [06-API-CONTRACT.md](06-API-CONTRACT.md) and `app/jobs/stages.py`. Streams code against the contract, not against each other's progress.

---

## Backend build order — do not reorder

Each step depends on the one before. Skipping ahead produces work that has to be redone.

1. **Schema and migrations** — `alembic/versions/001_initial_schema.py` from [03-DATA-MODEL.md](03-DATA-MODEL.md). Nothing else can be tested until tables exist.
2. **Auth and enrollment** — JWT, the two roles, `authorize_lecture_access`. Every later route depends on this dependency existing.
3. **Storage and upload** — the storage adapter, MIME and magic-byte validation, `POST /lectures`. Now real files enter the system.
4. **Pipeline stages in dependency order** — 01 → 02 ∥ 03 ∥ 04 → 05 → 06a → 06b → 07 → 08 → 09 → 10.
5. **Serving graph** — router, nodes, persona adapter, citation validator.

---

## Hour-by-hour

### Hours 1–4 · foundations

| Stream | Work |
|---|---|
| A | migration 001, repositories, `/health`, JWT auth, `authorize_lecture_access`, role dependencies |
| B | provider `base.py` wired to registry, `mock.py` fully working, `formula_guard` with tests |
| C | Next.js app, Tailwind, shadcn, **fonts and `messages/*.json` on day one**, login, teacher dashboard against fixtures |
| D | `seed_db.py` — teacher, 12 students, enrollments, the nine personas. `local.py` provider: whisper + EasyOCR working standalone |

**Gate 1 (hour 4):** a teacher can log in and see an empty dashboard · `pytest tests/unit/test_formula_guard.py` passes including the deliberate-mismatch case · seed data loads · whisper transcribes the demo clip from the command line.

*If Gate 1 fails:* stop feature work. Nothing downstream is worth building on a broken foundation.

### Hours 4–8 · intake and the first half of the pipeline

| Stream | Work |
|---|---|
| A | storage adapter, upload validation, `POST /lectures` all three doors, `jobs/runner.py`, stages 01 and 02 |
| B | stage 03 board reader, stage 04 visual analyst, `computer_science.yaml` lexicon, sense resolver lexicon path |
| C | upload screen with the three doors, processing status screen polling `/status`, stage list rendered from the server |
| D | `transcript_parser.py` for SRT/VTT/TXT, `test_persona_matrix.py` all nine cells plus boundaries at 49/50/74/75 |

**Gate 2 (hour 8):** upload a real video and get an audio file plus scene-change frames on disk · transcript rows in the database · the status screen ticks through real stages.

*If Gate 2 fails on stage 01:* switch the demo to Door C — transcript plus board photos — and keep going. Do not debug ffmpeg for three hours.

### Hours 8–12 · the differentiators

This block contains the two features the whole submission rests on. Protect it.

| Stream | Work |
|---|---|
| A | stage 05 reconcile — deterministic windowing and alignment, early PARTIAL publish |
| B | **stage 06b sense resolver end to end**, stage 07 translate with guard restore, `formula_records` written |
| C | student learning pack — timeline, moment cards, player sync, KaTeX formula block, verified badge |
| D | `test_sense_resolver.py` (board evidence selects the computing sense), `test_reconcile.py`, Gemini provider if a key is chosen |

**Gate 3 (hour 12) — the important one.** Take the demo lecture end to end through stage 07 and confirm, by eye:
- Moment 9 exists with the correct time range and the correct board frame attached
- `O(log n)` is byte-identical in the Hindi output
- **`root` resolved to the computing sense with the board diagram cited as evidence**

*If Gate 3 fails:* this is the moment to simplify, not at hour 20. Drop the LLM sense path entirely and ship lexicon-only. Drop the visual analyst to its OCR fallback. Both are already specified as valid degradations.

### Hours 12–16 · notes, retrieval, and the student experience

| Stream | Work |
|---|---|
| A | stage 08 neutral notes per language, stage 10 verify and publish, the formula diff gate |
| B | stage 09 chunk and embed, lecture-scoped pgvector retrieval, tutor node, citation validator |
| C | notes panel, glossary sense cards, ask box, evidence card, refusal state |
| D | `test_qa_scoped.py`, `test_qa_refuses.py`, process the demo lecture and store the result |

**Gate 4 (hour 16):** a student logs in, opens the demo lecture in Hindi, reads notes, asks a question and receives a cited answer · an out-of-lecture question is refused.

### Hours 16–20 · persona, polish, hardening

| Stream | Work |
|---|---|
| A | rate limiting, audit events, deletion cascade, `POST /retry` |
| B | persona adapter over notes, the nine directives, caching into `notes` |
| C | Arabic RTL pass, degraded and empty states, class sheet, the chat screen |
| D | `test_enrollment_access.py`, seed a second class to prove isolation, **finish the deck** |

**Gate 5 (hour 20):** Ravi's notes and Kunal's notes visibly differ on the same Moment while the formula is identical · Arabic renders RTL with `O(log n)` still left-to-right · a student from another class gets a 404.

### Hours 20–24 · freeze

**Hour 20 is a hard feature freeze.** Nothing new is started after it.

| Hours | Work |
|---|---|
| 20–21 | Full manual run of the [demo script](09-DEMO-SCRIPT.md). Fix only what breaks it. |
| 21–22 | Record the 90-second fallback video of the exact happy path. **Do this before you are tired.** |
| 22–23 | README, architecture diagram from `scripts/export_architecture.py`, attributions, deck final pass |
| 23–24 | Rehearse the demo three times out loud. Charge everything. Sleep if there is any. |

---

## Cut list — in this order

When time runs short, cut from the top. Decide by the gate, not by hope.

| Cut | What goes | Costs you |
|---|---|---|
| 1 | Simple/Detailed toggle | a SHOULD feature nobody will miss |
| 2 | Bangla and Arabic — demo Hindi only, keep the language switcher visible | breadth, not the core claim |
| 3 | The remedial and mastery loop | a nice-to-have from the old prototype |
| 4 | Class sheet UI — keep the data, cut the screen | the teacher-side persona view |
| 5 | Visual analyst → OCR fallback everywhere | weakens requirement 4; say so on stage |
| 6 | LLM sense path — lexicon only | generality; the demo terms still work perfectly |
| 7 | Doors B and C — video only | fallback resilience |

### Never cut

- **Formula Guard and the diff gate**
- **Sense Resolver, lexicon path**
- **Grounded refusal**
- **Evidence cards with timestamp, quote and board image**

Those four are the submission. Everything else is supporting material.

---

## The deck is a graded deliverable

The organisers require a PPT covering ten named sections. Teams routinely leave it to the final hour and it costs them. **Ishan owns it from hour 4, not hour 22.**

| # | Section | Owner | Source |
|---|---|---|---|
| 1 | Problem Statement | Ishan | [01-PRD §1](01-PRD.md) |
| 2 | Understanding of the Problem | Ishan | [01-PRD §1](01-PRD.md) — the channel table |
| 3 | Proposed Solution | Ujjwal | [01-PRD §4](01-PRD.md) |
| 4 | Key Features | Ujjwal | [01-PRD §2](01-PRD.md) — the seven-bullet mapping |
| 5 | AI Integration | Vipul | [05-AGENT-SPEC](05-AGENT-SPEC.md) — five agents, and what is deliberately *not* an agent |
| 6 | System Architecture / Workflow | Vipul | `scripts/export_architecture.py` — **generated from the running graph, not drawn** |
| 7 | Technology Stack | Vipul | [02-TRD §5](02-TRD.md) |
| 8 | Demonstration / Prototype | Yashi | live, with the recorded video as backup |
| 9 | Innovation & Uniqueness | Ujjwal | [01-PRD §5](01-PRD.md) — the three differentiators |
| 10 | Future Scope | Ishan | [01-PRD §7](01-PRD.md) — the WON'T list, stated as roadmap |

Two slides to get right: **section 6**, because a diagram generated from real code is visibly different from PowerPoint boxes, and **section 9**, because it is the only slide where the judges decide whether you built something or assembled something.

Also required by the organisers and easy to forget: acknowledge third-party components — the demo lecture's licence, the open-source models, and the libraries.

---

## Realism check

Three things in this plan deserve suspicion.

**The 24-hour scope is aggressive for four people.** The pipeline alone is eleven stages. If the team has not used LangGraph before, budget two hours to learn it and treat that as part of Gate 1 — and remember every node is a pure function, so the framework can be removed if it fights you.

**Gate 3 at hour 12 is the real deadline.** If the sense resolver and formula guard are not working by then, cuts 5 and 6 must happen immediately. Teams lose by defending a feature past the point where defending it is affordable.

**Local model performance on Apple Silicon is the unknown.** Whisper `small` on a 10-minute lecture should take 1–2 minutes. If it takes ten, switch to Door C for the demo and say plainly that hosted transcription is a configuration change, not a rewrite — which is true, because of the provider adapter.
