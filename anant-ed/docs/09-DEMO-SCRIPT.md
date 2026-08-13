# 09 — Demo Script

**4 minutes, then Q&A.** Written to be executed by someone who is tired, on unfamiliar wifi, in front of people.

---

## Before you walk on

| # | Check | Why |
|---|---|---|
| 1 | The demo lecture is **already processed and stored**, status READY | Never let four minutes depend on a pipeline finishing over venue wifi |
| 2 | A 2-minute clip is on the desktop, ready to drag | This is the live-upload proof, started early and revisited at the end |
| 3 | Six tabs open in order, all pre-loaded | Beats 1–5 plus the teacher dashboard. No typing URLs on stage. |
| 4 | The 90-second fallback video is open in a background tab | If the app dies, you keep going |
| 5 | Laptop on mains power, notifications off, browser zoom at 125% | The back row cannot read 100% |
| 6 | Phone hotspot on and tested | Venue wifi is the most likely failure |
| 7 | Two accounts logged in on two windows — Dr. Meera Joshi, and Ravi Sharma | No switching accounts on stage |

**The single rule:** if something breaks, keep talking and move to the next beat. Never debug in front of judges. Every beat below has an escape hatch.

---

## The four minutes

### 0:00 – 0:20 · The problem, in one sentence

> "A professor teaches Computer Science in English. She writes `O(log n)` on the board and draws a tree beside it. In that room are students who think in Hindi, in Bangla, in Arabic. By the time one of them translates a sentence, she has moved on — and the part they actually needed wasn't in the words at all. It was on the board."

Do not introduce the team. Do not name the stack. Do not say "we are excited to present."

### 0:20 – 0:45 · The teacher's entire job

Teacher window. Show the upload screen — title, language, target languages, one file.

> "This is everything the teacher does. She teaches, she uploads the recording, she closes her laptop. There is no review screen. There is no approve button. There is no publish step — we deliberately removed all of it."

**Drag the 2-minute clip in now and hit upload.** Say:

> "I've just started a real one. We'll come back to it."

Then switch away. It processes in the background for the next three minutes.

### 0:45 – 1:05 · What the agents did

Open the status tab for the already-processed lecture.

> "Eleven stages. Speech recognition, OCR on the board, computer vision on the diagrams, then translation, notes and verification. Each one is an agent, and none of them waits for a human. The lecture went live to twelve students two minutes after upload — before translation had even finished."

Point at one row: **"Reading the board · 19 of 19."**

> "Counts, not percentages. Fourteen of nineteen boards is checkable. Seventy-four percent is a number we made up."

### 1:05 – 1:45 · **BEAT 1 — the board decides the translation**

This is the strongest thing you have. Give it the most time.

Open the side-by-side tab. Two Hindi sentences.

> "The professor said: *start from the root of the tree.* Here's what a normal translation engine produces."

**`पेड़ की जड़ से शुरू करें`**

> "That means *start from the root of the plant.* The student is now learning gardening."

> "Here's ours."

**`tree के root से शुरू करें`**

> "Same sentence. Why the difference?"

Tap the glossary term. The evidence card opens.

> "Because at seven minutes and five seconds, this was on the board." — *show the tree diagram* — "Our vision agent saw a tree diagram. Our OCR read 'Binary Search Tree'. So `root` is the computing sense, not the plant. And that decision is locked for the entire lecture — the database physically cannot hold two meanings for one term."

> "A translation tool cannot do this. It never received the board. The problem statement says the meaning lives in the diagram — this is that, working."

### 1:45 – 2:10 · **BEAT 2 — the formula**

Same Moment. Cycle the language switcher: English → Hindi → Bangla → Arabic.

> "`O(log n)`. Same four characters, four languages. In Arabic the entire layout flips right-to-left and the formula stays left-to-right, because a formula has no language."

Point at the badge.

> "**Verified** isn't decoration. Before translation we freeze every formula, translate only the words around it, put the original back, then compare it character by character against what she wrote. If a single character moved, that item is withheld and the student sees the source instead. No human has to notice — it's a gate in code."

### 2:10 – 2:40 · **BEAT 3 — a grounded answer**

Ravi's window. Type in Hindi: `Binary search तेज़ क्यों है?`

> "He asks in Hindi, about an English lecture."

Answer appears with its evidence card.

> "The answer — and underneath it, where it came from. Seven-oh-five to seven fifty-eight. The exact sentence she said. The board photo from that second. He can tap the timestamp and hear her say it."

> "Every claim in this product carries its source. That's what replaced the teacher's approval — not nobody checking, but everybody able to check."

### 2:40 – 3:00 · **BEAT 4 — the refusal**

Type: `AVL rotation कैसे काम करता है?`

> "Now something she never taught."

The refusal renders.

> "*This lecture doesn't cover that. Here's what it does cover.* The model knows the answer. We don't let it say it. The moment it answers from outside the lecture, the student can't trust that anything came from the lecture."

Pause here. Let it land. This beat wins more judges than any feature.

### 3:00 – 3:30 · **BEAT 5 — one lecture, two students**

Split view: Ravi's notes and Kunal's notes on the same Moment.

> "Same lecture. Same second. Two students. Ravi scores 42% but reasons well — he's not weak, he's bored, so he gets a question before the answer. Kunal is struggling across the board — he gets one idea per card."

Point at both formulas.

> "Same formula. Same board photo. Same timestamp. The teaching changed. Nothing true changed. Nine learner personas, and none of them can alter a fact — the citation check runs *after* the personalisation, which is what makes that guarantee real rather than a promise."

### 3:30 – 3:50 · Back to the live upload

Return to the teacher tab.

> "That one I uploaded four minutes ago. Transcribed, board read, moments built, translated, published — while we were talking. Nobody touched it."

### 3:50 – 4:00 · Close

> "The teacher taught and uploaded. Everything else was agents. And every single thing on a student's screen can be traced back to the second it was taught. That's AnantED."

---

## Failure branches

| Beat | If it breaks | What you say and do |
|---|---|---|
| Upload (0:20) | file rejected or hangs | *"I'll leave that running."* Move on. Never return to it. Cut the 3:30 beat. |
| Status (0:45) | page won't load | Skip to Beat 1. The status screen proves nothing a judge cares about. |
| **Beat 1** | glossary or evidence card fails | You still have the two sentences. Show them from the slide instead and describe the board. **Do not skip this beat.** |
| Beat 2 | Arabic renders wrong | Show English → Hindi → Bangla and say Arabic RTL is implemented but rendering on this display. Do not linger. |
| Beat 3 | answer slow (>8s) | *"It's retrieving from this lecture only — it can't reach for anything else."* Fill the silence with why, not with apology. |
| Beat 3 | answer fails | Open the pre-loaded tab that already has the answer. |
| **Beat 4** | refusal fails | Say it plainly: *"That should refuse — it's the behaviour we're proudest of."* Then show it from the recorded video. |
| Beat 5 | notes not cached, slow | Both are pre-loaded in tabs. Use them. |
| **Everything** | app is down | Switch to the 90-second video. *"Let me show you the recording, then take your questions."* Then spend the recovered time on Q&A — that is where you win anyway. |

---

## The five hardest questions

### 1. "How do you know the AI output is correct if no teacher checks it?"

The question they will definitely ask.

> "Three things carry it. The formula gate is exact — a translated formula that doesn't byte-match the source is withheld automatically, and that's a diff in code, not a judgment. Every claim resolves to a Moment ID or it doesn't ship. And outside the lecture, it refuses.
>
> But the honest answer is that verification didn't disappear, it moved. A teacher gate is one person, under time pressure, approving in bulk. What we built instead shows every source on every claim — so the student, the teacher and you can check any statement in about three seconds.
>
> What it doesn't catch: a plausible-but-wrong explanation of a diagram, or a translation that reads fine and drifts in meaning. Those are real residual risks and they're in our security document."

Naming the gap is what makes the rest credible.

### 2. "Isn't this just a translation wrapper?"

> "A translation tool receives words. We receive the room.
>
> That word `root` had four valid Hindi translations. The words alone cannot choose between them — you need to know a tree diagram was on the board at that second. That's not translation, it's reconciling two channels against a shared clock. And it only works because it's one recording, so speech and board share a timeline.
>
> Take the board away and we're a translation wrapper. That's why the board is the product."

### 3. "You are psychologically profiling children. Justify that."

> "It's two teacher-assessed inputs and an eight-question self-assessment — marks and a reasoning level — on a three-by-three grid. It's a lookup table, not a model inference about a child's mind.
>
> Four rules. The label never reaches the student — no child is told they're a 'Slow Starter'. It never reaches a model provider; we send a teaching instruction like 'ask before revealing', never the marks or the name. It cannot change facts, only wording. And it's revisable — retake the assessment, change the marks.
>
> Teachers have always formed these judgments. Making it explicit and consistent is arguably fairer than leaving it in someone's head. But it needs a privacy review before real deployment, and our security document says so."

### 4. "What happens when the model is wrong about a formula?"

> "It doesn't ship. Before translation we replace every formula with a placeholder, translate around it, restore the original bytes, then compare character by character against the source. Mismatch means that item is withheld and the source shows instead.
>
> There's a row in the database for every check — original, restored, verdict. It's queryable. Want to see one fail? We have a fixture."

Have that fixture. Offer it. Almost nobody takes you up on it, and offering wins the point.

### 5. "Why not just use NotebookLM or ChatGPT?"

> "Those take documents. We take a room.
>
> NotebookLM cannot tell you what was on the whiteboard when she said 'this step'. It has no clock, so it can't put you back at 7:05 to hear her say it. It won't refuse — it'll answer from world knowledge and sound right. And it can't use a diagram to decide what a word means, because nobody gave it the diagram.
>
> The gap isn't intelligence. It's that we ingest the modality the lecture actually happened in."

### Also likely

**"Does this scale?"** — "One FastAPI service with background execution. No distributed queue, no GPU scheduling, no diarization. Post-MVP that's Celery with separate OCR and transcription workers. It's in the TRD as a stated boundary."

**"Where's the IBM BOB integration?"** — Answer honestly and briefly with whatever your position is. Do not improvise a claim.

**"What's your accuracy?"** — "We don't have a benchmark and won't invent one. What we can show is that when we're uncertain we say so — low-confidence formula extraction keeps the source, low-confidence sense resolution leaves the term in English."

---

## If you get cut to 60 seconds

Two beats. Nothing else.

1. **Beat 1** — the two Hindi sentences and the board photo that chose between them. *"The diagram decided the translation."*
2. **Beat 4** — the refusal. *"It knows the answer. We don't let it say it."*

Then: *"The teacher's whole job was to upload. Everything else was agents."*

That is the entire product in three sentences.
