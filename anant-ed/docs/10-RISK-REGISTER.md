# 10 — Risk Register

Every row has an **observable trigger** — the thing you will actually see when the risk is materialising. A mitigation you cannot time is not a mitigation.

**L** = likelihood, **I** = impact, both High / Med / Low.

---

## Build risks

| ID | Risk | L | I | Observable trigger | Mitigation |
|---|---|:--:|:--:|---|---|
| **R1** | **Model downloads not done in time.** Several GB across whisper, EasyOCR, NLLB-200, pix2tex, sentence-transformers. | H | H | It is past hour 2 and `scripts/download_models.py` has not been run to completion. | Hour 0, item 1 — start it before anything else and let it run in the background. If it is hour 12 and this is not done, switch `MODEL_PROVIDER=gemini` and accept the key dependency. Never download on venue wifi. |
| **R2** | **pgvector will not install on the demo machine.** | M | H | `CREATE EXTENSION vector;` errors during hour 0. | Use the `pgvector/pgvector:pg16` Docker image rather than a local Postgres. Verified at Gate 0 specifically so this surfaces in hour 1, not hour 6. Fallback: Supabase free tier, which ships pgvector enabled. |
| **R3** | **Whisper too slow on Apple Silicon.** | M | M | Transcribing the 10-minute demo clip takes more than 5 minutes on a warm run. | Use `small`, never `medium` or `large`. If still slow: switch the demo to Door C (transcript + board photos), which skips transcription entirely and still delivers six of the seven requirements. Say on stage that hosted transcription is a config change, not a rewrite — true, because of the provider adapter. |
| **R4** | **LangGraph learning curve eats build time.** | M | M | More than 2 hours spent on graph wiring rather than stage logic. | Every node is a pure function `def node(state) -> state`. If the framework fights you, delete `app/graph/` and call the same functions in sequence. You lose only checkpointing. This is designed in, not an emergency. |
| **R5** | **Scope creep past the hour-12 gate.** | H | H | Gate 3 fails and the team keeps debugging the failing feature instead of cutting. | Cuts 5 and 6 fire automatically at Gate 3 failure — LLM sense path drops to lexicon-only, visual analyst drops to OCR fallback. Both are already specified as valid degradations, so cutting is a config change, not a rewrite. The lead makes this call, not a consensus. |
| **R6** | **Deck left to the last hour.** | H | M | It is hour 18 and fewer than five of the ten required slides exist. | Ishan owns the deck from hour 4. Every slide maps to a finished document section, so writing it is transcription, not authoring. |
| **R7** | **Project committed into the home git repository.** | M | L | `git status` inside `anant-ed/` lists files from `~/Desktop`, `~/Downloads`, etc. | `git init` inside `anant-ed/` at hour 0, item 6. The home directory is itself a repo on this machine. |
| **R8** | **A team member becomes unavailable.** | L | H | Someone drops out or a machine dies. | Streams are separated by contract, not by conversation — `06-API-CONTRACT.md` and `stages.py` are frozen at hour 0. Any stream can be picked up by reading two files. Cut list absorbs the lost capacity. |

## Demo-content risks

| ID | Risk | L | I | Observable trigger | Mitigation |
|---|---|:--:|:--:|---|---|
| **R9** | **The board in the demo video is not legible.** The whole product rests on reading it. | H | H | OCR confidence under 0.6 on most frames, or you cannot read the board yourself on your own laptop. | Selection criteria at hour 0: camera close to the board, handwritten formula present, diagram present. **If you cannot read it, no model will.** Fallback: Door C with clean board photographs taken separately. |
| **R10** | **No suitable lecture found, or licensing is unclear.** | M | M | More than 90 minutes spent searching. | NPTEL or MIT OpenCourseWare — openly licensed, real professors, real boards. Record attribution in `sample_data/attribution.md` and cite it on the references slide. Hard fallback: record 10 minutes yourselves, phone on a tripod, close to a whiteboard. Stop searching at 90 minutes. |
| **R11** | **The demo lecture contains no handwritten formula.** | M | H | You reach Gate 3 and there is nothing for the Formula Guard to protect. | Checked as a hard criterion at hour 0. Without a formula, the second-strongest feature has nothing to demonstrate. An algorithms or data-structures lecture satisfies all five criteria at once. |
| **R12** | **No genuinely ambiguous term in the chosen lecture.** | L | H | The sense resolver has nothing to resolve, so Beat 1 has no content. | CS lectures supply this free — *root, tree, graph, table, key, stack, memory*. Confirm at least one is present and on the board before committing to the clip. |

## Runtime and demo-day risks

| ID | Risk | L | I | Observable trigger | Mitigation |
|---|---|:--:|:--:|---|---|
| **R13** | **Free-tier quota exhausted mid-demo.** | M | H | A `503 PROVIDER_UNAVAILABLE` during rehearsal, or the quota ledger nearing its ceiling. | The demo lecture is **pre-processed and stored** — the presentation makes no model calls except the one live Q&A. Provider responses are cached to `data/lectures/{id}/raw/`, so reruns never re-bill. The server-side quota ledger stops calls before the vendor does. |
| **R14** | **Venue wifi fails.** | H | H | Rehearsal shows packet loss or the app cannot reach the backend. | Everything runs locally: `STORAGE_PROVIDER=local`, local Postgres, local models. `MODEL_PROVIDER=local` needs no network at all. Phone hotspot tested in advance. 90-second fallback video in a background tab. |
| **R15** | **Arabic RTL layout breaks on the projector.** | M | M | Mirrored punctuation, formulas rendering right-to-left, or a collapsed layout at the projector's resolution. | Dedicated RTL pass in hours 16–20. KaTeX blocks forced `dir="ltr"` inside RTL containers. Demo-day branch: show English → Hindi → Bangla, state that Arabic is implemented, do not linger. |
| **R16** | **Devanagari, Bengali or Arabic render as boxes.** | M | H | Any tofu character (□) on any screen. | Noto fonts bundled in `frontend/public/fonts/` at hour 1, not loaded from a CDN. Test all four scripts on the actual demo machine and, if possible, the actual projector. |
| **R17** | **Formula Guard false positive withholds good content.** | M | M | Content marked `needs review` during rehearsal when the formula is visibly correct — usually whitespace or Unicode normalisation. | Round-trip test with the deliberate-mismatch fixture at Gate 1. Canonicalise whitespace before comparison, and document the canonicalisation. Withholding is the safe direction of failure, but a demo full of withheld items reads as broken. |
| **R18** | **Sense resolver picks the wrong meaning on stage.** Beat 1 is the whole pitch. | L | H | Rehearsal produces a translation you did not expect. | The demo terms resolve through the **curated lexicon**, deterministically, with no model involved. The LLM path only handles terms not in `computer_science.yaml`. This risk is engineered close to zero specifically because this beat matters most. |
| **R19** | **Demo laptop failure.** | L | H | Battery, display or OS problem during setup. | Mains power, notifications off, browser zoom pre-set. Second team laptop with the repository cloned and the database seeded. Fallback video also on a phone. |

## Judging risks

| ID | Risk | L | I | Observable trigger | Mitigation |
|---|---|:--:|:--:|---|---|
| **R20** | **"No human reviews AI output before students see it."** | H | H | Asked in Q&A. Near-certain. | Prepared answer in [09-DEMO-SCRIPT](09-DEMO-SCRIPT.md) Q1, ending by naming the two things the controls do *not* catch. Conceding the residual risk is what makes the rest credible. |
| **R21** | **"You are psychologically profiling children."** | M | H | Asked in Q&A, likely after seeing the class sheet. | Prepared answer, Q3. Four defences: the label never reaches the student, never reaches a provider, cannot change facts, and is revisable. Plus the honest admission that it needs a privacy review before real deployment. [07-SECURITY §6](07-SECURITY.md) is the backing. |
| **R22** | **"This is just a translation wrapper."** | M | H | Asked after a demo that under-showed the board. | Beat 1 is scheduled first among the feature beats and given the most time, precisely to pre-empt this. If Beat 1 goes well, this question does not get asked. |
| **R23** | **AI/BOB integration is a graded PPT section and the answer is thin.** | H | M | Slide 5 is written and the BOB paragraph is vague. | Decide the position before demo day and state it in one honest sentence. Do not improvise a claim on stage — an invented integration is worse than a stated absence. |
| **R24** | **Judges ask for an accuracy benchmark.** | M | M | "What's your WER / BLEU / accuracy?" | Prepared answer: no benchmark exists and one will not be invented. Pivot to demonstrable behaviour — low-confidence formula extraction keeps the source, low-confidence sense resolution leaves the term in English. Uncertainty is surfaced, not hidden. |

---

## The five to watch

Ranked by likelihood × impact, with an owner and a deadline. If only five things get tracked, these are them.

| Rank | Risk | Owner | Must be resolved by |
|:--:|---|---|---|
| 1 | **R1** models not downloaded | Ujjwal | Hour 2 |
| 2 | **R9** board illegible in the demo video | Yashi | Hour 2 |
| 3 | **R5** scope creep past Gate 3 | Ujjwal | Hour 12 |
| 4 | **R16** scripts rendering as boxes | Yashi | Hour 4 |
| 5 | **R20** the no-human-review question | Ujjwal | Before demo day |

R1 and R9 both must be closed inside the first two hours, and both are cheap to close then and expensive to close later. That is the whole argument for the hour-0 block.

---

## Risks accepted without mitigation

Stated deliberately. A register that mitigates everything is not honest.

| Risk | Why it is accepted |
|---|---|
| No malware scanning on uploads | ClamAV is the right control; it is out of scope for 24 hours. Documented in [07-SECURITY §4](07-SECURITY.md). |
| Single-process rate limiting | In-memory is adequate for a demo and inadequate for anything real. Named as a boundary, not hidden. |
| No accuracy benchmark | Building a credible one would consume the build. Behaviour under uncertainty is demonstrated instead. |
| Lectures capped at 15 minutes, single speaker, no diarization | An explicit non-goal in [01-PRD §7](01-PRD.md), not an unfinished feature. |
| Plausible-but-wrong diagram explanations | The residual risk of removing the human gate. Named in the security document and in the prepared Q&A answer. |
