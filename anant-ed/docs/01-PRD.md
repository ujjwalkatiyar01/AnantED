# 01 — Product Requirements Document

**Product:** AnantED — *Understand every lecture, in the language you think in.*
**Event:** BOB HACKS'26 · CSJMU × IBM · Problem Statement 1, The Smart Classroom
**Team:** PromptForge
**Status:** build-ready

---

## 1. The problem, restated precisely

A professor teaches Computer Science in English. During the lecture she explains a concept, draws a diagram, shows a graph, and writes formulas. In the room are students who follow English, Hindi, Bangla and Arabic to different degrees.

The lecture moves faster than a student can translate. Note-taking fails. And the part that matters most is often not in the speech at all — it is on the board, in a diagram, in a formula, or in the relationship between what was said and what was drawn at that moment.

After class the student has fragments and still does not understand.

### What makes this hard, and why translation alone fails

| Channel | Why a translation tool fails on it | What AnantED must do instead |
|---|---|---|
| Speech | Contains deixis — "this step", "look here", "as shown above". Translating those words reveals nothing about what was being pointed at. | Bind each sentence to the board state visible at that second. |
| Board handwriting | Abbreviated, partially occluded by the teacher, mixed text and equations. | OCR the board at the moments it changed, keep the original image, never discard it. |
| Diagrams and graphs | Meaning lives in structure — arrows, axes, levels, branching — not in readable text. | Understand the picture as a picture, separately from reading its letters. |
| Formulas and technical terms | A single altered character changes the lesson. `O(log n)` is not translatable prose. | Freeze them before translation, restore byte-identical, verify by diff. |
| Ambiguous vocabulary | *root*, *tree*, *graph*, *table*, *key*, *stack* each have an everyday sense and a computing sense. Translating "root of the tree" into Hindi as `पेड़ की जड़` teaches botany. | Resolve the sense using the board, then lock it for the whole lecture. |
| Pace | A student cannot pause a live room. | Post-lecture, navigable in 20–60 second moments. |
| Post-lecture questions | A generic chatbot invents answers and cites nothing. | Answer only from this lecture's evidence, with timestamp, quote and board image — and refuse otherwise. |

---

## 2. The seven mandated capabilities

PS-1 requires that a student select English, Hindi, Bangla or Arabic and automatically get all seven. Each maps to a named mechanism, not a generic "AI" claim.

| # | PS-1 requirement | AnantED mechanism | Priority |
|---|---|---|---|
| 1 | Translate the teacher's lecture | **Anchored translation** — every translated line retains the second it was spoken and the board visible then | MUST |
| 2 | Generate structured class notes | **Persona-conditioned notes** — overview, topic points, glossary, recap, written differently for each of nine learner personas | MUST |
| 3 | Read text from classroom images or whiteboards | **Board reader** — OCR plus formula extraction, run on scene-change frames at full resolution | MUST |
| 4 | Explain diagrams, graphs and charts | **Visual analyst** — a separate stage from OCR that classifies the figure and explains its structure, grounded to the transcript claim it supports | MUST |
| 5 | Preserve formulas and technical terms | **Formula & Technical-Term Guard** — freeze, translate around, restore, character-diff, publish only on match | MUST |
| 6 | Simple explanation of difficult concepts | **Nine-persona engine** — a 3×3 marks × thinking matrix drives explanation depth, scaffolding and framing | MUST |
| 7 | Ask questions using an AI assistant | **Grounded chat** — retrieval scoped to one lecture, every answer carries evidence, refuses when unsupported | MUST |

### The five mandated technologies

PS-1's "Expected AI Solution" names five. Each is a distinct, labelled stage — none is folded silently into another.

| Mandated | Stage | Note |
|---|---|---|
| Speech Recognition | Transcribe | timestamped segments |
| OCR | Read the board | text + LaTeX + confidence |
| Computer Vision | Understand diagrams | figure type and structure — **not** OCR |
| Machine Translation | Translate ×4 | guard-protected |
| Large Language Models | Reconcile · Sense · Notes · Tutor | the four jobs needing judgment |

---

## 3. Who uses it

### The teacher — Dr. Meera Joshi

Her job is to teach. **Her interaction with AnantED is: upload the recording. That is the entire workflow.**

She does not review transcripts. She does not approve translations. She does not press publish. She does not check formulas. Every one of those is done by an agent, and the result reaches students automatically the moment it verifies.

> **Success condition:** "I taught, I uploaded, and my students got it in their own language. I did nothing else."

Her students do not wait for the whole pipeline either. The lecture becomes readable as soon as the Moments exist — roughly two minutes after upload — and translation, notes and visual explanations fill in behind it. Nobody presses anything at either point.

This is a deliberate reversal of the obvious design. A teacher-approval gate sounds safer but adds the one thing the problem statement is complaining about — teacher effort — and creates a queue that stalls the whole system when she is busy. Correctness is instead guaranteed by machine verification (Section 6) and made checkable by the student, who sees the source of every claim.

### The student who needs another language — Ravi Sharma

Attends an English-medium class, reasons well, scores 42%, understands difficult material more confidently in Hindi. He wants to replay a section, see the board that went with it, read it in Hindi, and ask a question without being handed an invented answer.

> **Success condition:** "I understood the concept, and I could check exactly where it was taught."

### The absent student — Kunal Mishra

Missed class, struggling across the board. Needs a structured route in, not a 40-minute recording.

> **Success condition:** "I know the main ideas and what I still need to study."

---

## 4. What the product is

### The lecture becomes a set of Moments

The signature record is the **Moment** — a 20–60 second unit that holds, together and inseparably:

- the time range
- what was said, in the original language
- what it says in the student's language
- the board image visible during that range
- the text read off that board
- the formula, as written
- the topic and the one thing to remember

A lecture becomes roughly 18 Moments. Not an audio file plus a photo album — one joined record. Every note, every answer and every explanation in the product traces back to a Moment.

### Three ways a lecture enters

| Door | Input | Capabilities delivered | Use |
|---|---|---|---|
| **A** | one video file | all seven | the demo, and the real deployment |
| **B** | timestamped transcript (SRT/VTT) | four of seven — no board, no diagrams, no board-based sense resolution | fast testing; emergency fallback |
| **C** | transcript + 1–3 board photos | six of seven — loses only automatic alignment | strong fallback if speech recognition is slow |

All three converge after the reconcile stage and share the entire remainder of the pipeline.

### Why one video file matters

Audio and board share a clock **only if they came from one recording**. Separate audio plus separate photographs means alignment must be inferred. One fixed classroom camera means alignment is free — and it is what lets the board disambiguate the speech.

---

## 5. The three differentiators

Every team will translate a transcript. These are the things that will not appear in another submission.

### 5.1 The board decides the translation

The Sense Resolver is the sharpest expression of the problem statement's own thesis — that meaning lives in the diagram, not only the words.

When the professor says *"start from the root of the tree"*, a translation engine sees two ambiguous nouns. Hindi offers `जड़` (plant root), `वर्गमूल` (square root), `मूल` (origin), or the computing sense. AnantED reads the board at that second, finds a tree diagram and the text "Binary Search Tree", and resolves both words to their computing sense — then **locks that decision for the entire lecture** so no later Moment contradicts it.

The student can tap the term and see the reasoning: *"here this means the topmost node of a tree, not वर्गमूल — decided from the board diagram at 07:05."*

A text-only translator cannot do this. It never received the board.

### 5.2 Formula integrity as a verifiable guarantee

Before translation, every formula, code fragment, variable and curated technical term is replaced by a placeholder. Only the surrounding natural language is translated. The original span is then restored byte-identically, and the Quality agent compares the restored value against the source character by character.

- Match → published, marked **verified**.
- Mismatch → **that item is withheld**. The source is shown instead. The student never sees the corrupted version, and no human has to notice.

This is a release gate enforced in code, not a claim in a slide.

### 5.3 One lecture, nine teachings

The same Moment produces different notes for different learners. Ravi (low marks, high reasoning — *Hidden Gem*) is challenged with a predict-then-reveal question. Kunal (low marks, low reasoning — *Needs Support*) gets one idea per card in short sentences.

**The persona changes how it is taught. It never changes what is true.** The formula, the board image, the timestamp and the facts are identical across all nine. This is enforced: persona conditioning is applied to generation prompts only, and the citation validator runs after it, unconditionally.

The nine personas sit on a 3×3 matrix of marks × thinking, with communication as a delivery modifier:

| | Marks LOW | Marks MID | Marks HIGH |
|---|---|---|---|
| **Thinking HIGH** | Hidden Gem | Quiet Analyst | Silent Topper |
| **Thinking MID** | Slow Starter | Steady Middle | Consistent Performer |
| **Thinking LOW** | Needs Support | Effort Gap | Ratta Master |

Marks bands: below 50 = LOW, 50–74 = MID, 75+ = HIGH. Resolution is a deterministic table lookup — never a model guess.

**The persona label is never shown to a student.** It drives the prompt; the student sees only better-fitting material. Telling a child they are a "Slow Starter" is harmful and indefensible.

---

## 6. Correctness without a human in the loop

Removing teacher approval places the entire burden on machine verification. Four rules carry it:

1. **Nothing is asserted that cannot be pointed to.** Every note line, answer and explanation carries a Moment ID, a time range and a source. An artefact with no source is a bug and is not published.
2. **A formula has no language.** Byte-identical across all four languages, diff-verified before display.
3. **Persona changes teaching, never truth.** Enforced by running the citation validator after persona conditioning.
4. **Degrade to less, never to wrong.** Board unreadable → the board tab says so and the rest publishes. Sense unresolved → the term stays in English with a note. Translation fails → source text is shown. A missing note is recoverable; a wrong formula in a classroom is not.

Verification is not hidden — it is handed to the student. Because every claim shows its source, any reader can check any statement. That distributes verification to everyone rather than gating it on one busy person.

---

## 7. Scope

### MUST — the demo fails without these

- Video upload, three input doors, automatic processing to publication
- Timestamped transcription and translation into English, Hindi, Bangla, Arabic
- Board OCR with formula extraction on scene-change frames
- Diagram and graph explanation as a distinct capability
- Formula & Technical-Term Guard with a blocking diff gate
- Sense Resolver with board-derived evidence, locked lecture-wide
- Moments timeline with player synchronisation
- Persona-conditioned notes across nine personas
- Grounded chat with evidence cards and honest refusal
- Full UI translation including Arabic RTL, with formulas held LTR

### SHOULD — build once MUST is stable

- Simple/Detailed depth toggle that preserves citations
- Missed-class recap
- Glossary with pronunciation
- Weak-topic → mini-quiz → mastery loop repointed from quiz concepts to Moments

### WON'T — explicit non-goals, stated so they are not read as gaps

- Live or real-time lecture streaming
- Multi-speaker diarization
- Native Android or iOS apps
- LMS integration
- Teacher approval workflows — removed by design, see Section 3
- Any claim of FERPA or equivalent certification

---

## 8. Acceptance criteria for the demo

Each is checkable live by a judge.

| # | Criterion | How it is shown |
|---|---|---|
| 1 | A video uploads and reaches students with no further human action | Upload, then show the dashboard row reach published state |
| 2 | Four languages render correctly, including Arabic RTL | Switch languages on one Moment |
| 3 | A formula is byte-identical across all four | Show `O(log n)` in each, with the verified badge |
| 4 | A formula mismatch is withheld, not shown wrong | Run the prepared mismatch fixture |
| 5 | The board disambiguates a word | Show `पेड़ की जड़` beside `tree के root`, then the board photo that decided it |
| 6 | A diagram is explained, not merely transcribed | Open the tree diagram explanation |
| 7 | Two personas get different notes from one Moment | Ravi's notes beside Kunal's, formula identical |
| 8 | An answer carries timestamp, quote and board image | Ask why binary search is fast |
| 9 | An out-of-lecture question is refused | Ask about AVL rotation |
| 10 | A student cannot open another class's lecture | Attempt the unauthorised route |

Priority under time pressure: **5, 3, 9, 8**. Those four prove the product is trustworthy. Everything else proves it is complete.

---

## 9. Assumptions

- The lecture is recorded by one fixed camera with a microphone, capturing board and audio in a single file. The teacher or AV staff uploads it after class.
- Demo lectures are 8–12 minutes, single speaker, English, with at least one handwritten formula and one diagram on the board.
- Class data (12 students, marks, thinking and communication levels) is simulated for demonstration. The architecture is unchanged by real data.
- Persona strategies are illustrative and would be refined against real usage.
