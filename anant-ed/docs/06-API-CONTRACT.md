# 06 — API Contract

**Reads with:** [03-DATA-MODEL.md](03-DATA-MODEL.md), [04-PIPELINE.md](04-PIPELINE.md), [05-AGENT-SPEC.md](05-AGENT-SPEC.md)
One route file per section, all under `backend/app/api/routes/`.

---

## 1. Conventions

| | |
|---|---|
| Base | `/api/v1` |
| Auth | `Authorization: Bearer <JWT>` on everything except `/health` and `/auth/*` |
| Case | **camelCase** on the wire, **snake_case** in the database. Translation happens in the Pydantic schema layer. |
| IDs | UUID strings |
| Time | milliseconds as integers (`startMs`), timestamps as ISO 8601 UTC |
| Languages | `en` · `hi` · `bn` · `ar` |
| Paging | opaque `cursor` + `limit`, never offset |

### There is no publish, approve, or review endpoint

This is deliberate and load-bearing. `verify_publish` writes `processingStatus` and `publishedAt` itself, and `reconcile` publishes early as `PARTIAL`. **No route exists through which a human can gate, delay, approve or unpublish a lecture.** If you are looking for one, see [01-PRD.md §3](01-PRD.md) — its absence is the architecture.

The only human-initiated lifecycle actions are create and delete.

### Error envelope

Every non-2xx response, without exception:

```json
{ "error": { "code": "FORBIDDEN", "message": "…", "requestId": "uuid" } }
```

| Status | Code | Used when |
|---|---|---|
| 400 | `VALIDATION_ERROR` | malformed body or query |
| 401 | `UNAUTHENTICATED` | missing, expired or malformed token |
| 403 | `FORBIDDEN` | authenticated but not permitted — wrong role, or not enrolled |
| 404 | `NOT_FOUND` | absent **or inaccessible** — never distinguish the two |
| 409 | `INVALID_TRANSITION` | e.g. re-running a lecture already processing |
| 413 | `PAYLOAD_TOO_LARGE` | over `MAX_VIDEO_MB` / `MAX_IMAGE_MB` |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | MIME or magic-byte check failed |
| 422 | `NOT_READY` | resource exists but its stage has not run yet |
| 429 | `RATE_LIMITED` | with `Retry-After` |
| 503 | `PROVIDER_UNAVAILABLE` | model or quota failure; a local fallback was attempted first |

> A student requesting a lecture they are not enrolled in gets **404, not 403.** 403 confirms the lecture exists, which leaks class structure.

### Authorization rule

Every route taking a `lectureId` calls the same dependency before reading data, queuing work, signing a URL or invoking a model:

```python
lecture = await lecture_repo.get_or_404(lecture_id)
await authorize_lecture_access(current_user, lecture, action="view" | "ask" | "manage")
```

Teacher access is ownership. Student access is an active row in `enrollments` matching the lecture's `class_code`. **The enrollment predicate is pushed into the query itself**, not applied to results afterwards. Client-supplied role, ownership or enrollment claims are never trusted.

---

## 2. Health

### `GET /health`

No auth. Written to diagnose a failing demo in one request.

```json
{
  "status": "ok",
  "ffmpeg": true,
  "database": true,
  "pgvector": true,
  "provider": "local",
  "models": { "whisper": true, "ocr": true, "embeddings": true, "formulaOcr": false },
  "version": "0.1.0"
}
```

Returns `200` when the service is up even if a component is false — the payload, not the status code, reports degradation.

---

## 3. Auth — `auth.py`

### `POST /auth/login`

```json
{ "email": "teacher@ananted.in", "password": "…" }
→ { "accessToken": "…", "refreshToken": "…", "expiresIn": 900,
    "user": { "id": "…", "displayName": "Dr. Meera Joshi",
              "role": "teacher", "preferredLanguage": "en" } }
```

Access token 15 minutes, refresh 7 days. The JWT carries `sub` and `role` only — never email, enrollment, persona or lecture data.

### `POST /auth/refresh` · `POST /auth/logout`

Refresh rotates and revokes the old token. Logout revokes the session.

### `GET /auth/me`

Returns the current user. **For a student the response omits `persona`, `marks`, `thinkingBand` and `commBand`** — those exist server-side to shape notes and are never sent to the student's browser. Teachers receive them for their own class.

---

## 4. Lectures — `lectures.py`

### `POST /lectures` — teacher only

`multipart/form-data`. The one action the teacher performs.

| Field | Required | Notes |
|---|---|---|
| `title` | yes | 1–200 chars |
| `classCode` | yes | must be a class this teacher owns |
| `inputDoor` | yes | `video` · `transcript` · `transcriptWithBoards` |
| `sourceLanguage` | yes | |
| `targetLanguages` | yes | JSON array, subset of the four |
| `media` | door A | video file |
| `transcript` | doors B, C | `.srt` / `.vtt` / `.txt` |
| `boards[]` | door C | 1–3 images |

Validation: MIME allowlist **and** magic bytes, size caps, duration caps, image count. Then persist, create a `processing_run`, start the graph, and return — **inside 3 seconds**. Processing is never synchronous.

```json
201 {
  "id": "…", "title": "Binary Search Trees",
  "inputDoor": "video", "processingStatus": "UPLOADED",
  "statusUrl": "/api/v1/lectures/{id}/status"
}
```

Errors: `403` not a teacher or not their class · `413` too large · `415` bad type · `400` door/file mismatch.

### `GET /lectures`

Query: `cursor?`, `limit=20`, `status?`

Teachers see lectures they own. Students see lectures for classes they are actively enrolled in **that have a `publishedAt`** — which, because `reconcile` publishes early, includes `PARTIAL` ones.

```json
{ "items": [{
    "id": "…", "title": "Binary Search Trees",
    "processingStatus": "PARTIAL", "durationMs": 580000,
    "targetLanguages": ["hi","bn","ar"],
    "capabilities": { "hasBoard": true, "hasVisuals": true, "hasTimestamps": true },
    "momentsCount": 18, "publishedAt": "2026-08-13T09:14:22Z",
    "detail": "Hindi ready · Bangla and Arabic translating"
  }], "nextCursor": null }
```

`detail` is a server-rendered plain-language line so the client never has to compose state text.

### `GET /lectures/{id}`

Full metadata plus per-language availability and a quality summary. Never returns a permanent object URL.

```json
{ "id": "…", "title": "…", "sourceLanguage": "en",
  "processingStatus": "READY", "durationMs": 580000, "momentsCount": 18,
  "capabilities": { "hasBoard": true, "hasVisuals": true, "hasTimestamps": true },
  "availableLanguages": [
    { "code": "hi", "notesReady": true, "translationReady": true }
  ],
  "quality": { "formulasVerified": 4, "formulasWithheld": 0, "sensesLocked": 6,
               "boardsUnreadable": 0 } }
```

`quality` is the honest self-report. `formulasWithheld > 0` means those items show source text instead — visible to both roles.

### `DELETE /lectures/{id}` — teacher owner only

`204`. Cascades through assets, runs, moments, translations, senses, formula records, notes, chunks, questions and flags. Object-store deletion runs through a retry job. An audit event is written first and survives the deletion.

---

## 5. Assets — `assets.py`

### `POST /lectures/{id}/assets` — teacher owner only

Adds a board photo after creation, capped at three total. Used when a board frame was unreadable.

### `GET /lectures/{id}/assets/{assetId}/url`

Returns a **short-lived signed URL**, minted only after authorization succeeds.

```json
{ "url": "https://…", "expiresAt": "2026-08-13T09:20:00Z", "contentType": "image/jpeg" }
```

Buckets are private. Object keys are opaque UUIDs, never filenames. A permanent object URL never appears in a response, a note, a log or a model prompt.

---

## 6. Status — `status.py`

### `GET /lectures/{id}/status`

The teacher's processing screen. Stage names come from `app/jobs/stages.py` — the client renders whatever the server sends and never hardcodes the list.

```json
{
  "lectureId": "…", "processingStatus": "PROCESSING",
  "currentStage": "translate", "elapsedMs": 192000, "estimatedTotalMs": 330000,
  "publishedAt": "2026-08-13T09:14:22Z",
  "stages": [
    { "key": "prepare",        "label": "Preparing audio and board frames", "state": "done",    "elapsedMs": 4000 },
    { "key": "transcribe",     "label": "Transcribing speech",              "state": "done",    "elapsedMs": 112000 },
    { "key": "read_board",     "label": "Reading the board",                "state": "running", "done": 14, "total": 19 },
    { "key": "analyze_visual", "label": "Understanding diagrams",           "state": "running", "done": 6,  "total": 19 },
    { "key": "translate",      "label": "Translating",                      "state": "waiting" }
  ],
  "parallelGroup": ["transcribe","read_board","analyze_visual"],
  "warnings": [{ "code": "OCR_LOW_CONFIDENCE", "message": "3 of 19 boards unreadable" }],
  "retryable": true
}
```

**Progress is reported as counts, never percentages.** "14 of 19 boards" is checkable; "74%" is a fiction.

`publishedAt` being non-null while `processingStatus` is `PROCESSING` is normal and expected — that is the early publish at `reconcile`. Clients should read it as *students already have this*.

Poll every 3–5 seconds while non-terminal. Authorized to both roles.

### `POST /lectures/{id}/retry` — teacher owner only

Resumes from the failed stage. Idempotent; `409` if a run is already active. This is a recovery action, **not** an approval action — it cannot alter what publishes, only re-attempt what failed.

---

## 7. Moments — `moments.py`

### `GET /lectures/{id}/moments`

Query: `lang`, `cursor?`, `limit=50`

```json
{ "language": "hi", "translationAvailable": true,
  "items": [{
    "id": "…", "sequenceNo": 9, "startMs": 425000, "endMs": 478000,
    "topicLabel": "Binary search efficiency",
    "keyTakeaway": "…",
    "originalTranscript": "start from the root of the tree …",
    "translatedTranscript": "tree के root से शुरू करें …",
    "ocrText": "Binary Search Tree\nTime Complexity: O(log n)",
    "formulaLatex": "O(\\log n)",
    "formulaVerified": true,
    "visualExplanation": "…",
    "assetIds": ["…"]
  }], "nextCursor": null }
```

When a language has not finished translating, `translationAvailable` is `false` and `translatedTranscript` is null — the client falls back to source text rather than showing an empty card.

`formulaVerified: false` means the item was withheld; the client renders the source and a "needs review" marker rather than the translated form.

### `GET /lectures/{id}/moments/{momentId}`

One Moment, expanded, with resolved asset references for the detail screen.

---

## 8. Notes — `notes.py`

### `GET /lectures/{id}/notes`

Query: `lang`, `detail=simple|detailed`

**Persona is resolved server-side from the authenticated user.** It is never a query parameter — a student cannot request another persona's notes, and the label never travels to the browser.

First request for a `(lecture, language, persona)` triple runs `persona_adapter` over the neutral set and caches the result. Subsequent requests are served from cache.

```json
{ "lectureId": "…", "language": "hi", "detail": "simple",
  "sections": {
    "overview": "…",
    "topicWiseKeyPoints": [
      { "topic": "Binary search efficiency", "points": ["…"], "sourceMomentIds": ["…"] }
    ],
    "glossary": [
      { "term": "root", "meaning": "tree का सबसे ऊपर वाला node",
        "keptInEnglish": true, "evidence": "board showed a tree diagram at 07:05" }
    ],
    "recap": "…"
  },
  "updatedAt": "…" }
```

`422 NOT_READY` while stage 08 has not run. Every section carries `sourceMomentIds`; a section that cannot be attributed is omitted, never invented.

---

## 9. Glossary and senses — `glossary.py`

### `GET /lectures/{id}/glossary`

The locked sense decisions, with the evidence that produced each. This endpoint is the audit trail for the product's sharpest claim.

```json
{ "lectureId": "…", "language": "hi",
  "items": [{
    "term": "root",
    "chosenSense": "the topmost node of a tree",
    "keptInEnglish": true,
    "rejected": ["जड़ (plant root)", "वर्गमूल (square root)", "मूल (origin)"],
    "evidence": "board showed a tree diagram at 07:05",
    "evidenceMomentId": "…", "evidenceAssetId": "…",
    "confidence": 0.94, "resolved": true
  }] }
```

`resolved: false` means the term stayed in the source language deliberately; the client says so rather than hiding it.

### `GET /lectures/{id}/explain-visual/{assetId}`

Query: `lang`, `detail`

```json
{ "assetId": "…", "visualType": "diagram",
  "description": "a branching structure, three levels, each node with two children",
  "explanation": "…", "linkedMomentIds": ["…"],
  "qualityStatus": "ok" }
```

`qualityStatus: "degraded"` means the vision provider was unavailable and this is an OCR-derived summary. Stated, not disguised.

---

## 10. Ask — `qa.py`

### `POST /lectures/{id}/ask`

```json
{ "question": "Binary search तेज़ क्यों है?",
  "language": "hi",
  "detail": "simple",
  "intent": "ask" }
```

`intent` is optional. When the client sends it — because the student tapped a control rather than typed — the router uses it literally and skips classification. Free text omits it and gets classified, defaulting to `ask` below the confidence threshold.

**Stateless.** No conversation history is accepted or used. Each question is answered independently. A client rendering a thread is displaying history, not supplying context.

Grounded response:

```json
{ "questionId": "…", "grounded": true, "intent": "ask",
  "answer": "हर comparison में search area आधा हो जाता है …",
  "citations": [{
    "momentId": "…", "startMs": 425000, "endMs": 478000,
    "transcriptSnippet": "every step removes about half of the remaining search space",
    "assetId": "…", "formulaLatex": "O(\\log n)", "formulaVerified": true
  }],
  "modelPath": "local" }
```

Refusal — **a 200, not an error**:

```json
{ "questionId": "…", "grounded": false, "intent": "ask",
  "answer": "इस lecture में इसका उत्तर नहीं है।",
  "citations": [],
  "refusalReason": "NO_SUFFICIENT_EVIDENCE",
  "lectureCovers": ["binary search", "tree traversal", "O(log n)"],
  "modelPath": "local" }
```

Refusal is a correct outcome and must not be rendered as a failure. `lectureCovers` lets the UI redirect the student usefully.

Rate limited per user per lecture: `QA_PER_MINUTE=5`, `QA_PER_DAY=50`. `429` with `Retry-After`.

**Server-side guarantees, enforced regardless of model output:** retrieval filters on the authorised `lectureId` before similarity search; every returned `momentId` is verified as a member of the retrieved set; an answer citing anything else is rejected and regenerated.

### `GET /lectures/{id}/questions`

Teacher only. Questions asked on their lecture, **without student identity** — the Doubt Bot's anonymity is preserved at the API layer, not by the UI choosing not to render a name.

---

## 11. Enrollments — `enrollments.py`

### `GET /classes/{classCode}/students` — teacher only

The class sheet. Includes `marks`, `thinkingBand`, `commBand`, `persona` and `parentName`. **Teacher-only, always.**

### `POST /classes/{classCode}/enrollments` · `DELETE /…/{studentId}` — teacher only

Removing an enrollment revokes lecture access immediately; no cached signed URL survives beyond its expiry.

---

## 12. Students — `students.py`

### `GET /students/me/profile`

The student's own view. Returns marks, thinking and communication bands, mastered and weak topics — **and never the persona label**. A student is not told they are a "Slow Starter".

### `POST /students/me/assessment`

```json
{ "answers": [2, 0, 3, 1, 1, 0, 2, 3] }
→ { "thinkingBand": "high", "commBand": "low", "updatedAt": "…" }
```

Eight answers in, two bands out. The persona is then resolved by table lookup in `personas/matrix.py` and stored server-side. **The response deliberately omits it.** The student sees their axes; the teacher sees the persona.

---

## 13. Route summary

| Method | Path | Teacher | Student |
|---|---|:--:|:--:|
| GET | `/health` | ○ | ○ |
| POST | `/auth/login` `/auth/refresh` `/auth/logout` | ○ | ○ |
| GET | `/auth/me` | ✅ | ✅ |
| POST | `/lectures` | ✅ | ✕ |
| GET | `/lectures` · `/lectures/{id}` | own | enrolled |
| DELETE | `/lectures/{id}` | own | ✕ |
| POST | `/lectures/{id}/assets` | own | ✕ |
| GET | `/lectures/{id}/assets/{aid}/url` | own | enrolled |
| GET | `/lectures/{id}/status` | own | enrolled |
| POST | `/lectures/{id}/retry` | own | ✕ |
| GET | `/lectures/{id}/moments` · `/moments/{mid}` | own | enrolled |
| GET | `/lectures/{id}/notes` | own | enrolled |
| GET | `/lectures/{id}/glossary` | own | enrolled |
| GET | `/lectures/{id}/explain-visual/{aid}` | own | enrolled |
| POST | `/lectures/{id}/ask` | own | enrolled |
| GET | `/lectures/{id}/questions` | own | ✕ |
| GET | `/classes/{code}/students` | own | ✕ |
| POST/DELETE | `/classes/{code}/enrollments` | own | ✕ |
| GET | `/students/me/profile` | ✕ | ✅ |
| POST | `/students/me/assessment` | ✕ | ✅ |

○ unauthenticated · ✅ allowed · ✕ forbidden · own = owner only · enrolled = active enrollment required

**Twenty-two routes. None of them publishes, approves or reviews anything.**
