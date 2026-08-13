# CLAUDE.md — AnantED

Project instructions and accumulated context. Read this before touching anything.

---

## 1. What this is

**AnantED** — an AI multilingual classroom assistant. A teacher records one lecture on a fixed classroom camera and uploads the file. Everything after that is done by AI agents. Students then read that lecture as structured notes in English, Hindi, Bangla or Arabic, where every note, formula and answer traces back to the second it was taught and the whiteboard visible at that moment.

**Event:** BOB HACKS'26 · CSJMU × IBM · **Problem Statement 1, The Smart Classroom**
**Team:** PromptForge — Ujjwal Katiyar (lead), Yashi Savita, Vipul Tiwari, Ishan Singh Bhadoria

### The problem-number trap — read this before reusing any old material

The Round 1 deck (29 July 2026) says **"Problem Statement 3 — The Smart Classroom."** The Final problem statement (12 August 2026) says **PS-1 is The Smart Classroom**; PS-3 became a rural healthcare clinic.

**The name carried over. The problem did not.**

| | Round 1 "Smart Classroom" | Final PS-1 "Smart Classroom" |
|---|---|---|
| Core pain | teacher cannot see understanding during a lecture | students cannot follow the *language* of the lecture |
| Inputs | teacher types a topic | lecture video: speech, board, diagrams, formulas |
| Output | quiz, live dashboard, at-risk flags | multilingual notes, explanations, cited Q&A |
| Languages | never mentioned | **EN / HI / BN / AR — the entire point** |

Any asset labelled "PS-3" or "Smart Classroom" from before 12 August solves the **wrong problem**. Do not port its features in without checking against Section 2.

---

## 2. The seven requirements — the only scope that counts

PS-1 requires a student to pick a language and automatically get all seven. Every feature must map to one.

| # | Requirement | Mechanism |
|---|---|---|
| 1 | Translate the lecture | Anchored translation — every line keeps its timestamp and board |
| 2 | Structured class notes | Persona-conditioned notes, nine variants |
| 3 | Read board/whiteboard text | Board reader — OCR + `pix2tex` on scene-change frames |
| 4 | Explain diagrams, graphs, charts | Visual analyst — **a separate stage from OCR** |
| 5 | Preserve formulas and technical terms | Formula & Technical-Term Guard, diff-gated |
| 6 | Simple explanation of difficult concepts | The nine-persona engine |
| 7 | Ask questions via an AI assistant | Grounded chat with evidence cards and honest refusal |

Five technologies are named in the brief and each gets its **own labelled stage**, never folded into another: Speech Recognition, OCR, Computer Vision, Machine Translation, LLMs.

> OCR reads *what is written*. Computer Vision reads *what the picture means*. Collapsing them fails requirement 4 — showing extracted text is not explaining a graph.

---

## 3. The four rules. Never break these.

1. **Never assert what you cannot point to.** Every note line, answer and explanation carries a Moment ID, a time range and a source. An artefact with no source is a bug and must not publish.
2. **A formula has no language.** `O(log n)` is byte-identical in all four languages, LTR even inside Arabic, and diff-verified before display.
3. **Persona changes the teaching, never the truth.** Nine students may get nine explanations of one Moment. All nine get the same formula, board image, timestamp and facts. Enforced by running `citation_validator` *after* `persona_adapter`.
4. **Degrade to less, never to wrong.** A missing note is recoverable. A wrong formula in a classroom destroys the reason this product exists.

---

## 4. The decisions already made — do not relitigate

### The teacher does nothing after uploading

**There is no review screen, no approval step, no publish button, and no approval column in the database.** The teacher teaches, uploads, and is finished. `verify_publish` writes the terminal status and publishes to students itself.

This was an explicit correction made during design. An earlier wireframe had a "Review before publishing" screen; it was deleted. If you find yourself adding an approval gate, you are undoing a decision.

Correctness is carried instead by machine verification plus **visible evidence** — because every claim shows its source, verification is distributed to whoever reads it rather than gated on one busy person.

### One video file

Audio and board share a clock only if they came from one recording. One fixed classroom camera means alignment is free, and it is what lets the board disambiguate the speech. The camera never moves, so the board region is found once and reused — and occluded parts can be recovered from later frames.

### Three input doors, one engine

| Door | Input | Delivers |
|---|---|---|
| A | one video | 7 of 7 requirements — **this is the demo** |
| B | timestamped transcript (SRT/VTT) | 4 of 7 — no board, no diagrams, no board-based sense resolution |
| C | transcript + 1–3 board photos | 6 of 7 |

All three converge at `reconcile` and share everything after it. Door B must never be the demo — every differentiator disappears.

### LangGraph, with a discipline rule

LangGraph handles wiring: typed state, conditional edges, Postgres checkpointing, and a generated architecture diagram. It does **not** handle intelligence.

- **Deterministic work stays deterministic code.** ffmpeg, OCR, embeddings, retrieval, the formula diff, the persona lookup. None of these may become an LLM call.
- **Only five things are real agents:** Topic Labeller, Sense Resolver, Visual Analyst, Notes Writer, Tutor.
- **Every node is a pure function** `def node(state) -> state`. Delete `app/graph/` and the pipeline still runs, called in sequence. The framework is never load-bearing.

Rejected: n8n. The pipeline is Python libraries, not SaaS API calls; n8n would mean building the Python backend anyway plus a second service to host.

### At most one API key

Nine of eleven stages need no key, including the entire trust layer. `MODEL_PROVIDER` switches between `mock` (fixtures, no network — the frontend develops against this), `local` (zero keys, slower), and `gemini` (one key, upgrades the four judgment jobs). Never import a provider directly; go through `app/providers/registry.py`.

### Four pipeline decisions (settled — see [04-PIPELINE.md](docs/04-PIPELINE.md))

| Decision | Chosen | Why |
|---|---|---|
| **Notes generation** | Neutral set per language at ingest (4 generations), persona applied at serve time and cached | 36 pre-generated sets would blow a free-tier quota and add minutes to ingestion. Persona logic stays in one place. |
| **Sense resolution** | Hybrid — curated lexicon first, LLM only for unlisted terms | The demo terms resolve deterministically and cannot misfire on stage; the LLM path keeps it general. |
| **Moment construction** | Deterministic 20–60s windowing and alignment; LLM writes only the topic label and takeaway | Code enforces the duration constraint, so a model can never violate it. Labels are cosmetic if they fail. |
| **Publish point** | Early `PARTIAL` at `reconcile`; `READY` at `verify_publish` | Students open the lecture ~2 min after upload. Everything downstream adds to a lecture they are already reading. |

**Publication happens twice, and never involves a human at either point.**

### Three agent decisions (settled — see [05-AGENT-SPEC.md](docs/05-AGENT-SPEC.md))

| Decision | Chosen | Consequence |
|---|---|---|
| **Persona adapter scope** | **Notes only.** Concept explanations, visual explanations, formula views and Tutor answers pass through unchanged. | The nine-teachings differentiator is visible in the notes tab only. Keeps the chat fast and maximally literal to evidence. |
| **Tutor memory** | **Stateless.** Each question answered independently; the chat thread is display history, not context. | Follow-ups like *"why?"* or *"explain that again simply"* will not resolve. Documented as a stated limitation, not a bug. |
| **Simple/Detailed toggle** | **Stacks** one level from the persona baseline where one exists (notes); acts **absolutely** everywhere else. | Without this split the toggle would be undefined for three of five agents. |

**The five agents are:** Topic Labeller · Sense Resolver (LLM path only) · Visual Analyst · Notes Writer · Tutor. Everything else is deterministic code.

**Naming correction:** there is no "Reconciler" agent. Reconciliation — windowing and board alignment — is pure code. The stage-05 agent only writes topic labels, and is named for that.

### Nine personas, not ten

3×3 matrix, marks × thinking, communication as a **delivery modifier only**:

| | Marks LOW | Marks MID | Marks HIGH |
|---|---|---|---|
| **Thinking HIGH** | Hidden Gem | Quiet Analyst | Silent Topper |
| **Thinking MID** | Slow Starter | Steady Middle | Consistent Performer |
| **Thinking LOW** | Needs Support | Effort Gap | Ratta Master |

Bands: `<50` LOW, `50–74` MID, `75+` HIGH. Resolution is a table lookup in `app/personas/matrix.py` — **never a model guess**.

**"All-Rounder" is not a persona.** The old `VedAI.jsx` prototype had it as a tenth entry and seeded Isha Singh with it; that was a bug. She is a Silent Topper with high communication. Remove All-Rounder wherever it appears.

**The persona label is never shown to a student.** Teacher-facing only. Telling a child they are a "Slow Starter" is harmful and indefensible on stage.

---

## 5. The three differentiators — protect these above all else

### The board decides the translation (Sense Resolver)

The professor says *"start from the root of the tree."* Hindi offers `जड़` (plant root), `वर्गमूल` (square root), `मूल` (origin), or keeping the English computing term. AnantED reads the board at that second, finds a tree diagram and the text "Binary Search Tree", and resolves to the computing sense — then **locks it lecture-wide** via `UNIQUE (lecture_id, term)`.

- Correct: `tree के root से शुरू करें`
- What a normal translator produces: `पेड़ की जड़ से शुरू करें` — the student is now learning gardening.

This is the sharpest proof of the problem statement's own thesis: meaning lives in the diagram. A text translator cannot do it — it never received the board.

### Formula integrity as a verifiable gate

Freeze protected spans → translate only the surrounding language → restore byte-identically → character-diff against source. Match publishes with a **verified** badge; mismatch **withholds that item** and shows the source instead. Backed by rows in `formula_records`, so it is auditable rather than asserted.

### One lecture, nine teachings

Ravi (42%, high thinking, *Hidden Gem*) gets a predict-then-reveal challenge. Kunal (35%, low thinking, *Needs Support*) gets one idea per card. Same Moment, same formula, same board photo, same timestamp.

---

## 6. Repository conventions

```
backend/app/
  graph/        LangGraph only. Nodes are pure functions. Removable.
  services/     Deterministic code. NO LLM CALLS EVER.
  providers/    The only place a model is invoked. base.py is the contract.
  personas/     matrix.py is a lookup table, not a model.
  jobs/stages.py  Canonical stage names. Nothing may invent a stage name elsewhere.
  lexicon/      Protected and ambiguous term lists.
  prompts/      Versioned markdown. Prompts are not string literals in code.
```

- **`jobs/stages.py` is the single source of truth** for stage names and order. The frontend status page renders from it.
- **Frontend types are generated** from OpenAPI into `types/api.generated.ts`. Do not hand-write them.
- **The UI itself is translated**, not only the content — `frontend/messages/{en,hi,bn,ar}.json`. Noto Devanagari, Bengali and Arabic fonts must be bundled or text renders as boxes.
- **`data/` is gitignored** and holds uploaded media, extracted audio, board frames and cached provider responses.

### Environment gotchas

- Apple Silicon: use **EasyOCR, not PaddleOCR** (Paddle on Mac ARM is an install fight). Whisper `small`, not `medium`.
- Run `scripts/download_models.py` **on day one**. Several GB. Never on venue wifi.
- The home directory is itself a git repository. Run `git init` inside `anant-ed/` before any commit so this project does not land in the home repo.

---

## 7. Demo facts — use these exact values everywhere

Consistency across docs, wireframes and code matters; a judge notices when numbers drift.

```
Lecture   Binary Search Trees · Dr. Meera Joshi · 9m40s · English · 18 moments
Moment 9  07:05 – 07:58
Spoken    "start from the root of the tree ... every step removes about half
           of the remaining search space"
Board     a tree diagram (3 levels), and "Time Complexity: O(log n)"
Hindi     tree के root से शुरू करें
Wrong     पेड़ की जड़ से शुरू करें          ← the contrast to show on stage
Students  Ravi Sharma   42%  thinking High  comm Low   Hidden Gem      Hindi
          Kunal Mishra  35%  thinking Low   comm Low   Needs Support   Hindi
          Anjali Kashyap 72% thinking High  comm Mid   Quiet Analyst   Bangla
Class     12 students, CS Sem 3
```

The demo lecture must contain **a handwritten formula and a diagram**, or the two strongest features have nothing to prove themselves on. Source it from NPTEL or MIT OpenCourseWare — openly licensed, and cite it on the references slide.

**Pre-process the demo lecture before presenting.** Live upload is shown only with a 2-minute clip as proof the pipeline runs. Never let a 4-minute presentation depend on processing over venue wifi.

---

## 8. State of the work

### Documents (`docs/`) — ALL TEN WRITTEN AND AUDITED

| File | Contents |
|---|---|
| 01-PRD.md | seven-bullet mapping, personas, three differentiators, acceptance criteria |
| 02-TRD.md | two-graph architecture, stack, publish-twice model, NFRs, test list |
| 03-DATA-MODEL.md | full DDL, 14 tables, the two trust tables, no approval column |
| 04-PIPELINE.md | 11 stages, technology traceability table (§3), door matrix, Moment 9 trace |
| 05-AGENT-SPEC.md | five agents with typed schemas, serving graph, injection defence |
| 06-API-CONTRACT.md | 22 routes, none of which publishes or approves |
| 07-SECURITY.md | threat model, injection defence, the honest profiling section (§6) |
| 08-BUILD-PLAN.md | hour-0 list, 4 streams, 6 gates, ordered cut list, deck ownership |
| 09-DEMO-SCRIPT.md | 4-minute beats, failure branch per beat, 5 prepared judge answers |
| 10-RISK-REGISTER.md | 24 risks with observable triggers, top-5 watch list, accepted risks |

**Audit pass completed (2026-08-13).** Every document was checked against PS-1's seven bullets and five mandated technologies, and against the others. Five defects found and fixed:

1. CLAUDE.md listed "Reconciler" as an agent while also saying no such agent exists → Topic Labeller
2. TRD said four jobs need a model; the agent spec defines five → corrected, cross-referenced
3. TRD §2.4 described only one publish point, missing the early PARTIAL at reconcile → rewritten as "publishes twice"
4. The PRD never mentioned PARTIAL at all — a mid-stream decision had not propagated backwards → added to §3
5. The five mandated technology names existed only in the PRD → traceability table added as 04-PIPELINE §3

Lesson recorded for future edits: **when a decision changes mid-stream, update the earlier documents in the same sitting.** Defects 3 and 4 were both back-propagation failures.

### Code — phases

| Phase | Scope | State |
|---|---|---|
| **P0** Hour-0 block | models download, demo clip, `git init`, pgvector, fixtures | **partly done** — see gaps below |
| **P1** Backend foundation | config, JWT + scrypt, error envelope, JSON logging, `authorize_lecture_access`, rate limiter, audit | **done** |
| **P2** Data layer | 14 models, repositories, session, migration 001, cross-dialect types | **done** |
| **P3** Providers & services | mock / local / gemini behind one registry, response cache, storage, media, scene detect, transcript parser, embeddings, retrieval, personas, lexicon | **done** |
| **P4** Ingestion pipeline | stages 01–10, runner with checkpoint + resume, publish-twice | **done** |
| **P5** Serving + API | intent router, 6 serving nodes, `citation_validator`, all 22 routes + signed-blob route, `main.py` | **done** |
| **P6** Backend tests | 51 tests, all green | **done** |
| **P7** Frontend | design tokens, API client, 4-locale i18n, all components, 10 routes | **done** |
| **P8** Frontend tests | 7 component tests + typecheck + production build, all green | **done** |
| **P9** Integration | both halves running together, verified in a browser | **done** |
| **P10** Demo hardening | real demo lecture, Postgres, fonts, rehearsal | **not started** |

### What is verified, and how

- **Backend: 51 tests pass** (`cd backend && ./.venv/bin/python -m pytest`). Runs on SQLite with `MODEL_PROVIDER=mock`, so the suite needs no database server, no models and no keys.
- **Frontend: 7 tests pass**, `tsc --noEmit` clean, `next build` produces 10 routes.
- **End to end, in a browser:** teacher upload → pipeline → student reads notes in 4 scripts → asks a question → gets a cited answer → asks an off-topic one → gets a refusal.

**Three real bugs were found by writing the tests, not by reading the code:**

1. **The grounded refusal did not fire.** Vector similarity alone could not separate an off-topic question (scored 0.405) from a legitimate on-topic one (0.25) — bag-of-words embeddings match on function words like "what is the". Fixed by adding a **lexical anchor** to `services/retrieval.py`: a chunk grounds an answer only if it shares a topic-bearing word with the question, unless the vector match is strong enough (≥0.6) to stand alone. This is the product's honesty guarantee; it was silently broken.
2. **Scene detection could return zero board frames.** The fallback seeked to a *guessed* timestamp that could be past the end of the clip. This matters more than the test implies: the design says the camera never moves, so a lecture with no scene changes is expected — and it would have silently lost its board, which is what the Sense Resolver reads. Fixed by probing real duration, with a first-frame last resort.
3. An assessment-band test asserted the wrong boundary. The test was wrong, not the code; boundaries are now pinned explicitly.

### Known gaps — do not present these as done

- **Noto fonts are not bundled.** `scripts/fetch_fonts.sh` exists but has not completed. macOS renders all four scripts from system fonts, so this looks fine on this laptop and will show boxes on another machine (risk R16).
- **Postgres and pgvector are unverified.** Everything so far runs on SQLite via `scripts/dev_bootstrap.py`. Docker is not installed on this machine. `/health` honestly reports `pgvector: false`.
- **Local and Gemini providers are unexercised.** Only `mock` has been run. No model has been downloaded; `MODEL_PROVIDER=local` and `=gemini` are written but untested.
- **Topic labels are weak on the heuristic path** — the keyword labeller produces "good · morning · everyone". Honest but poor on stage. The LLM Topic Labeller fixes this; it needs the one key.
- **No Playwright e2e test** — `playwright.config.ts` and the e2e spec are still empty.
- **Door C (transcript + boards) has no automated test.** Doors A and B do.

### Next actions, in order

1. **P10 first, because it has lead time:** source and clip the demo lecture (NPTEL / MIT OCW; must contain a handwritten formula, a diagram, and an ambiguous term *on the board*), and run `scripts/download_models.py`.
2. Run `scripts/fetch_fonts.sh` to completion and commit the woff2 files.
3. Stand up Postgres (`docker compose up -d db`), run `alembic upgrade head`, and re-run the suite against it — the migration DDL has never executed.
4. Add the one Gemini key and exercise the `gemini` provider path end to end.
5. `git init` inside `anant-ed/` before any commit. The home directory is itself a repo.

Docs are the source of truth. Code that contradicts a doc is wrong, or the doc must be amended in the same sitting — never leave them split.

### Other assets on this machine

| Path | What it is |
|---|---|
| `~/vedai/src/VedAI.jsx` | The Round-1 PS-3 prototype, from when this project was called **VedAI**. Keep this path literal — the file on disk still has that name. 1150 lines, React, no backend. **Its AI has never worked** — it posts to the Anthropic API from the browser with no key and no version header, so every feature silently serves hardcoded fixtures. Useful only for its brand system and persona model. |
| `~/Desktop/hackathon/` | "Lecture Twin" — a different PS-1 design, complete docs, no implementation. Its one-video insight was adopted. It explicitly **rejected** learner personas; we did not. |
| `~/Downloads/ClassBridge AI — …md` | A third PS-1 spec. Source of the Formula Guard and security model. Its 9-agent linear pipeline and audio+photos input model were **not** adopted. |
| Claude Design project `e4f58b5f-…` | The wireframe set. T1–T4, T6 teacher; S1–S8 student. T5 was deleted; S8 is the agent chat. |

---

## 9. Working style for this project

- Go one document or one component at a time. Do not attempt the whole build in one pass.
- Plain declarative English in docs. Tables over prose. No marketing language, no emoji.
- When a claim is made, state how it is enforced — in code, in a constraint, or in a test.
- Name limitations before a judge finds them. A limitation you state reads as engineering maturity; one they discover reads as inexperience.
- Never claim compliance certification. This is a hackathon prototype and says so.
