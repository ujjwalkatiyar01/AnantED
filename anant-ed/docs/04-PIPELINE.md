# 04 — Ingestion Pipeline

**Reads with:** [01-PRD.md](01-PRD.md), [02-TRD.md](02-TRD.md), [03-DATA-MODEL.md](03-DATA-MODEL.md)
Canonical stage names live in `backend/app/jobs/stages.py`. Nothing may invent a stage name elsewhere.

---

## 1. Shape

```
                    upload  ─────────────────────────┐
                                                     ▼
                                          ┌────────────────────┐
                                          │  01  prepare       │
                                          └──────────┬─────────┘
                        ┌────────────────────────────┼────────────────────────────┐
                        ▼                            ▼                            ▼
              ┌────────────────────┐      ┌────────────────────┐      ┌────────────────────┐
              │ 02  transcribe     │      │ 03  read_board     │      │ 04  analyze_visual │
              └──────────┬─────────┘      └──────────┬─────────┘      └──────────┬─────────┘
                        └────────────────────────────┼────────────────────────────┘
                                                     ▼
                                          ┌────────────────────┐
                                          │  05  reconcile     │──▶ ★ PUBLISHES HERE
                                          └──────────┬─────────┘    students get the
                                                     ▼               timeline as PARTIAL
                                          ┌────────────────────┐
                                          │  06a formula_guard │
                                          └──────────┬─────────┘
                                                     ▼
                                          ┌────────────────────┐
                                          │  06b sense_resolve │
                                          └──────────┬─────────┘
                                                     ▼
                                          ┌────────────────────┐
                                          │  07  translate ×4  │
                                          └──────────┬─────────┘
                                                     ▼
                                          ┌────────────────────┐
                                          │  08  write_notes   │
                                          └──────────┬─────────┘
                                                     ▼
                                          ┌────────────────────┐
                                          │  09  index_chunks  │
                                          └──────────┬─────────┘
                                                     ▼
                                          ┌────────────────────┐
                                          │  10  verify_publish│──▶ ★ READY
                                          └────────────────────┘
```

Stages 02, 03 and 04 run concurrently once `prepare` finishes — 02 works on the audio, 03 and 04 on the frames, and none needs another's output. `reconcile` waits for all three. Concurrency is expressed by graph shape; no threading code is written by hand.

**Publication happens twice.** `reconcile` publishes early as `PARTIAL`, so students have the transcript and timeline roughly two minutes after upload. `verify_publish` upgrades to `READY`. There is no human step at either point.

---

## 2. The stages

### 01 · prepare

| | |
|---|---|
| **Reads** | `source_path` |
| **Writes** | `audio_path`, `duration_ms`, `frames[]`, `board_region` |
| **Uses** | ffmpeg · no key |
| **Teacher sees** | "Preparing audio and board frames" |

Extracts a mono 16 kHz WAV, preserving the original upload. Then finds the board region **once** — the camera is fixed, so this is measured on the first frames and reused for the whole lecture — and captures a full-resolution frame **every time the board changes**, using a scene-change threshold rather than a fixed interval.

A 10-minute lecture has roughly 17,000 frames, of which about 31 differ meaningfully. Capturing on change instead of on a timer is what keeps stages 03 and 04 affordable.

**Fails when** the file is corrupt, has no video stream, or exceeds duration limits. **Fallback:** none — this is terminal. Status `FAILED`, nothing published.

### 02 · transcribe

| | |
|---|---|
| **Reads** | `audio_path`, `source_language` |
| **Writes** | `segments[{start_ms, end_ms, text, confidence}]` |
| **Uses** | faster-whisper `small` (default) · Gemini (optional) · no key by default |
| **Teacher sees** | "Transcribing speech" |

Produces timestamped segments. Segment boundaries are the model's own; windowing into Moments happens later in `reconcile`, not here.

**Fails when** the model is missing or the hosted provider is out of quota. **Fallback:** hosted → local retry once. If local also fails, the lecture continues on the visual track alone with a warning, and `has_timestamps` is set false.

### 03 · read_board

| | |
|---|---|
| **Reads** | `frames[]`, `board_region` |
| **Writes** | `board_reads[{asset_id, text, confidence, formula_latex, formula_confidence}]` |
| **Uses** | EasyOCR + `pix2tex` · no key |
| **Teacher sees** | "Reading the board · 14 of 19" |

OCR on the cropped board region of each captured frame, then `pix2tex` on candidate formula areas.

**Never fabricates a formula.** When `pix2tex` confidence is low, the crop and the plain OCR text are retained and `formula_latex` is left null with a recorded confidence. A missing formula is recoverable; an invented one is not.

**Fails when** the board is illegible throughout. **Fallback:** `has_board = false`; the board tab tells the student the board could not be read in this lecture, and everything else publishes normally.

### 04 · analyze_visual

| | |
|---|---|
| **Reads** | `frames[]`, `segments[]` (as hint) |
| **Writes** | `visual_facts[{asset_id, visual_type, description, confidence}]` |
| **Uses** | Gemini (optional) · local heuristic fallback |
| **Teacher sees** | "Understanding diagrams" |

A **different job from stage 03**. Stage 03 reads the letters; this stage reads the picture — whether the figure is a diagram, graph, chart, table or plain text, and what its structure means. This is the stage that satisfies PS-1's "explain diagrams, graphs and charts" requirement. Showing extracted text instead does not satisfy it.

Its output also feeds the Sense Resolver: knowing that frame 14 contains a *tree diagram* is what later decides the meaning of "root".

**Fails when** no vision provider is configured or quota is exhausted. **Fallback:** a deterministic summary built from OCR text, stored with `quality_status = degraded`. It does not pretend to have understood the figure.

### 05 · reconcile — and the early publish

| | |
|---|---|
| **Reads** | `segments[]`, `board_reads[]`, `visual_facts[]`, `duration_ms` |
| **Writes** | `moments[]`, and publishes the lecture as `PARTIAL` |
| **Uses** | deterministic windowing + LLM for labels only |
| **Teacher sees** | "Matching speech to the board" → then "Live for 12 students" |

**Windowing is deterministic.** Segments are grouped into 20–60 second windows by timestamp, respecting sentence boundaries where possible. Because the constraint is enforced in code, `lecture_moments.moment_duration_20_to_60s` can never be violated by a model's judgment.

**Alignment is deterministic.** Each window takes the board state in force during its range — the most recent frame captured at or before the window start, plus any frame captured inside it.

**Only the topic label and key takeaway come from a model**, and both are cosmetic. If the labeller is unavailable, labels fall back to keyword extraction and the Moment is otherwise complete.

Once Moments are written, the stage sets `processing_status = PARTIAL` and `published_at = now()`. **Students can open the lecture from this point.** They get the source-language transcript, the timeline, the board images and the player. Everything after this stage adds to a lecture students are already reading.

**Fails when** there are no segments and no frames. **Fallback:** terminal `FAILED`.

### 06a · formula_guard

| | |
|---|---|
| **Reads** | `moments[]` |
| **Writes** | `protected_spans[{moment_id, token, original, span_type}]` |
| **Uses** | regex + `lexicon/protected_terms.py` · no key |
| **Teacher sees** | "Protecting formulas and terms" |

Detects LaTeX-like expressions, inline mathematics such as `O(log n)`, code fragments, variable names and curated technical terms. Each exact span is replaced with a unique token — `<FORMULA_01>`, `<TERM_02>` — and the original is recorded.

Pure code. No model. This is a correctness control and must be reproducible.

**Fails:** effectively cannot. Zero detections simply means nothing to protect.

### 06b · sense_resolve

| | |
|---|---|
| **Reads** | `moments[]`, `board_reads[]`, `visual_facts[]` |
| **Writes** | `sense_decisions[]`, one row per term, locked lecture-wide |
| **Uses** | curated lexicon first, LLM only for unlisted terms |
| **Teacher sees** | "Resolving word meanings · 6 terms" |

**Hybrid by design.**

**Path 1 — lexicon (deterministic, no key).** `lexicon/subjects/computer_science.yaml` lists known polysemous terms with their candidate senses and the visual evidence that selects each. *root* with a tree diagram on the board resolves to the computing sense, every time, with no model involved. These are the terms the demo depends on, so they cannot misfire on stage.

**Path 2 — LLM (for anything unlisted).** Terms not in the lexicon are detected by back-translation disagreement: translate the term alone, translate it in context, and if the results differ it is ambiguous. The model is then given the surrounding speech, the board text and the detected figure type, and returns a sense with a confidence and the evidence it used.

**Either path locks the decision for the whole lecture.** `sense_decisions` is `UNIQUE (lecture_id, term)` — the database cannot hold two meanings for one term in one lecture, so Moment 14 cannot contradict Moment 9.

**Low confidence, or no provider for path 2:** the term is not translated. It stays in the source language with a short note. The student sees an honest gap rather than a wrong word.

### 07 · translate

| | |
|---|---|
| **Reads** | `moments[]`, `protected_spans[]`, `sense_decisions[]`, `target_languages[]` |
| **Writes** | `translations{lang: [...]}`, `formula_records[]` |
| **Uses** | NLLB-200 distilled or LibreTranslate · no key |
| **Teacher sees** | "Translating · HI, BN, AR" |

For each Moment and each target language: substitute the protection tokens, apply the locked sense decisions, translate only the surrounding natural language, then restore each token with its **exact original byte sequence**. A short plain-language explanation line is appended beneath each restored formula.

Every restoration writes a `formula_records` row holding the original, the restored value and a verdict. The verdict is computed here; it is *enforced* in stage 10.

**Fails when** the translation model is unavailable. **Fallback:** that language is skipped and flagged. The lecture stays `PARTIAL` and the UI shows source text with `translationAvailable: false`. Other languages are unaffected.

### 08 · write_notes

| | |
|---|---|
| **Reads** | `moments[]`, `translations{}` |
| **Writes** | `notes` — **one neutral set per language** |
| **Uses** | LLM, template fallback |
| **Teacher sees** | "Writing notes" |

Stage 8 writes **four note sets, not thirty-six** — one per target language, with `persona = 'neutral'`. Each contains overview, topic-wise key points, glossary and recap, and every section records the Moment IDs it came from.

Persona conditioning does **not** happen here. It happens in the serving graph, on first request, and is cached back into `notes` under that persona key. This keeps ingestion cheap (4 generations per lecture rather than 36), keeps all persona logic in one place, and still produces nine genuinely different outputs.

**Fails when** no LLM is available. **Fallback:** template-assembled notes built from Moment takeaways. Flat, but grounded and never invented.

### 09 · index_chunks

| | |
|---|---|
| **Reads** | `moments[]`, `translations{}` |
| **Writes** | `knowledge_chunks` with `vector(384)` embeddings |
| **Uses** | sentence-transformers multilingual · no key |
| **Teacher sees** | "Indexing for questions" |

Each Moment is split into bounded chunks that retain `lecture_id`, `moment_id`, language, time range, transcript snippet and source asset IDs — so a retrieved chunk can always be rendered as an evidence card.

**Fails when** the embedding model is missing. **Fallback:** Q&A falls back to keyword search over Moments, still scoped to one lecture, still cited.

### 10 · verify_publish

| | |
|---|---|
| **Reads** | everything |
| **Writes** | `quality_flags[]`, final `processing_status` |
| **Uses** | deterministic · no key |
| **Teacher sees** | "Verifying" → "Live for 12 students" |

Four checks:

1. **Formula integrity.** Every `formula_records` row is diffed character by character. Any mismatch sets `verified = false`, writes a `blocking` flag, and **withholds that item** — the source is shown in its place. The lecture is not failed; the item is.
2. **Token accounting.** Every protection token appears exactly once, with no unknown or duplicated tokens.
3. **Citation integrity.** Every note section resolves to real Moment IDs in this lecture.
4. **Sense completeness.** Unresolved terms are recorded as warnings, not blockers.

Then: all core outputs present and verified → `READY`. Core present, enrichment missing → stays `PARTIAL` with the gaps named. No usable artefact → `FAILED`.

---

## 3. Traceability to the mandated technologies

PS-1's "Expected AI Solution" paragraph names five technologies. Each has its own stage. None is folded silently into another, so each can be pointed at individually.

| PS-1 names | Stage | Evidence it is genuinely present |
|---|---|---|
| **Speech Recognition** | 02 `transcribe` | timestamped segments with per-segment confidence |
| **OCR** | 03 `read_board` | board text, `pix2tex` LaTeX, confidence per frame |
| **Computer Vision** | 04 `analyze_visual` | figure type and structure, produced **without** using OCR text as the answer |
| **Machine Translation** | 07 `translate` | four languages with byte-exact span restoration |
| **Large Language Models** | 05 (labels) · 06b · 04 · 08 · serving | the five agents in [05-AGENT-SPEC](05-AGENT-SPEC.md) |

Stages 03 and 04 are deliberately separate. Collapsing them is the failure mode that turns requirement 4 — *explain diagrams, graphs and charts* — into a text dump.

## 4. Which stages each door runs

| Stage | A · video | B · transcript | C · transcript + boards |
|---|:--:|:--:|:--:|
| 01 prepare | ✅ | — | — |
| 02 transcribe | ✅ | — | — |
| 03 read_board | ✅ | — | ✅ |
| 04 analyze_visual | ✅ | — | ✅ |
| 05 reconcile | ✅ | ✅ | ✅ |
| 06a formula_guard | ✅ | ✅ | ✅ |
| 06b sense_resolve | ✅ | partial¹ | ✅ |
| 07–10 | ✅ | ✅ | ✅ |

¹ Without a board, sense resolution loses its evidence source and can only use surrounding text — the weakest form.

Capability flags set on the lecture row:

| Door | `has_board` | `has_visuals` | `has_timestamps` | Requirements met |
|---|:--:|:--:|:--:|---|
| A | true | true | true | 7 of 7 |
| B | false | false | from file | 4 of 7 |
| C | true | true | from file | 6 of 7 |

The UI reads these flags and hides tabs it cannot fill, rather than rendering empty ones.

---

## 5. Checkpointing and reruns

State is written to Postgres after **every** stage, keyed by `lecture_id` as the thread id. A failed run resumes at the failed stage.

Separately, every provider response is cached to `data/lectures/{id}/raw/`. Rerunning a stage never re-hits a rate-limited or paid API — on a free tier this is the difference between a working demo and a throttled one.

```bash
python -m app.jobs.runner --lecture lec_8f3a21 --from-stage translate
```

Concretely: translation dies at 03:40 because the quota ran out. You fix the key and rerun. Transcription is not repeated. The board is not read again. The Moments are already published and students never noticed.

All stages are idempotent by `(lecture_id, stage)`. A retry never duplicates a Moment or a chunk.

---

## 6. Worked trace — Moment 9

Lecture: **Binary Search Trees** · Dr. Meera Joshi · 9m40s · English → Hindi, Bangla, Arabic.

| Stage | What it produces for this Moment |
|---|---|
| **01** | `audio.wav`; 31 frames. `frame_014` at 07:05 (tree diagram appears), `frame_015` at 07:41 (formula written). |
| **02** | `07:12–07:19` "start from the root of the tree"<br>`07:55–08:03` "every step removes about half of the remaining search space" |
| **03** | `frame_015` → text `"Binary Search Tree / Time Complexity: O(log n)"`, conf 0.91, `formula_latex = O(\log n)`, conf 0.88 |
| **04** | `frame_014` → `visual_type: diagram`, "a branching structure, three levels, each node with two children" |
| **05** | Moment 9, `07:05–07:58`. Both segments, both frames, OCR text, formula, topic *"Binary search efficiency"*. **Lecture published as PARTIAL — students can now open it.** |
| **06a** | `<TERM_01>` = `Binary Search`, `<FORMULA_01>` = `O(log n)` |
| **06b** | Term **root** is in the lexicon. Candidates: `जड़` (plant), `वर्गमूल` (square root), `मूल` (origin), keep-as-`root`. Board evidence: stage 04 reported a *tree diagram* at 07:05; stage 03 read *"Binary Search Tree"*. → **computing sense, keep `root`.** Evidence recorded: *"board showed a tree diagram at 07:05."* Same for **tree**. Both locked lecture-wide. |
| **07** | Sent: `"start from the <TERM_root> of the <TERM_tree>"` → Hindi.<br>Restored: **`tree के root से शुरू करें`**<br>What an unguarded translator returns: **`पेड़ की जड़ से शुरू करें`** — *start from the root of the plant*.<br>Also: `Binary Search की time complexity O(log n) होती है`<br>Explanation line: `सरल व्याख्या: हर चरण में खोज क्षेत्र आधा हो जाता है।` |
| **08** | Neutral Hindi notes reference Moment 9. Ravi's *Hidden Gem* version and Kunal's *Needs Support* version are generated later, on request. |
| **09** | Two chunks, both carrying `moment_id`, `07:05–07:58`, and `frame_014`. |
| **10** | `O(log n)` vs `O(log n)` → identical. `verified = true`. Both tokens present once. Notes cite real Moments. → **READY.** |

The demo moment is the stage 07 row: two Hindi sentences side by side, and the board photograph that decided which one is correct.

---

## 7. Failure behaviour, in one table

| What breaks | What students get |
|---|---|
| Board unreadable | transcript, timeline, translation, notes. Board tab explains the gap. |
| Vision provider down | OCR-based summary, marked degraded. No invented figure description. |
| One language fails | other languages unaffected; that one shows source text. |
| Formula mismatch | that item withheld, source shown. Lecture still publishes. |
| Sense unresolved | term stays in English with a note. |
| Embeddings missing | Q&A falls back to keyword search, still scoped and cited. |
| Pipeline dies mid-run | timeline already live from stage 05; rerun resumes at the failed stage. |

Every row reduces content. No row produces something false.
