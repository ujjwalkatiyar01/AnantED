# 03 — Data Model

**Reads with:** [01-PRD.md](01-PRD.md), [02-TRD.md](02-TRD.md)
One PostgreSQL database holds records and retrieval vectors together. Every table below has a corresponding file in `backend/app/db/models/`.

---

## Schema

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ─────────────────────────────────────────────────────────────────────────
-- people
-- ─────────────────────────────────────────────────────────────────────────

CREATE TABLE users (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email              TEXT NOT NULL UNIQUE,
    display_name       TEXT NOT NULL,
    role               TEXT NOT NULL CHECK (role IN ('teacher','student')),
    preferred_language TEXT NOT NULL DEFAULT 'en'
                       CHECK (preferred_language IN ('en','hi','bn','ar')),

    -- three-axis profile. Teacher-facing only; never rendered to the student.
    marks              SMALLINT CHECK (marks IS NULL OR marks BETWEEN 0 AND 100),
    thinking_band      TEXT CHECK (thinking_band IN ('low','mid','high')),
    comm_band          TEXT CHECK (comm_band IN ('low','mid','high')),
    persona            TEXT CHECK (persona IN (
                           'hidden_gem','quiet_analyst','silent_topper',
                           'slow_starter','steady_middle','consistent_performer',
                           'needs_support','effort_gap','ratta_master')),
    assessed_at        TIMESTAMPTZ,

    parent_name        TEXT,
    auth_subject       TEXT UNIQUE,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_users_role ON users (role);

-- A student sees a lecture only if a row exists here. Never inferred.
CREATE TABLE enrollments (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    teacher_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    class_code  TEXT NOT NULL,
    active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (student_id, class_code)
);
CREATE INDEX idx_enrollments_student ON enrollments (student_id, active);
CREATE INDEX idx_enrollments_class   ON enrollments (class_code, active);

-- ─────────────────────────────────────────────────────────────────────────
-- lectures
-- ─────────────────────────────────────────────────────────────────────────

CREATE TABLE lectures (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    class_code        TEXT NOT NULL,
    title             TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),

    input_door        TEXT NOT NULL CHECK (input_door IN
                          ('video','transcript','transcript_with_boards')),
    source_language   TEXT NOT NULL DEFAULT 'en'
                      CHECK (source_language IN ('en','hi','bn','ar')),
    target_languages  TEXT[] NOT NULL DEFAULT ARRAY['en']::TEXT[]
                      CHECK (target_languages <@ ARRAY['en','hi','bn','ar']::TEXT[]),
    duration_ms       INTEGER CHECK (duration_ms IS NULL OR duration_ms >= 0),

    -- No approval state exists. See note 3.
    processing_status TEXT NOT NULL DEFAULT 'UPLOADED'
                      CHECK (processing_status IN
                          ('UPLOADED','PROCESSING','READY','PARTIAL','FAILED')),

    -- What this lecture can actually offer. Drives which tabs the UI renders.
    has_board         BOOLEAN NOT NULL DEFAULT FALSE,
    has_visuals       BOOLEAN NOT NULL DEFAULT FALSE,
    has_timestamps    BOOLEAN NOT NULL DEFAULT FALSE,

    published_at      TIMESTAMPTZ,          -- written by verify_publish, not by a human
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_lectures_teacher ON lectures (teacher_id, updated_at DESC);
CREATE INDEX idx_lectures_class   ON lectures (class_code, published_at DESC);
CREATE INDEX idx_lectures_status  ON lectures (processing_status);

CREATE TABLE lecture_assets (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id        UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    asset_type        TEXT NOT NULL CHECK (asset_type IN (
                          'SOURCE_VIDEO','SOURCE_AUDIO','TRANSCRIPT_FILE',
                          'BOARD_FRAME','BOARD_PHOTO','FORMULA_CROP','THUMBNAIL')),
    storage_key       TEXT NOT NULL UNIQUE,   -- opaque UUID path, never a filename
    original_filename TEXT,
    mime_type         TEXT NOT NULL,
    byte_size         BIGINT NOT NULL CHECK (byte_size > 0),
    captured_at_ms    INTEGER CHECK (captured_at_ms IS NULL OR captured_at_ms >= 0),
    sort_order        SMALLINT NOT NULL DEFAULT 0,

    ocr_text          TEXT,
    ocr_confidence    REAL CHECK (ocr_confidence IS NULL OR ocr_confidence BETWEEN 0 AND 1),
    formula_latex     TEXT,
    formula_confidence REAL CHECK (formula_confidence IS NULL OR formula_confidence BETWEEN 0 AND 1),
    visual_type       TEXT CHECK (visual_type IS NULL OR visual_type IN
                          ('diagram','graph','chart','table','text','unknown')),
    visual_description TEXT,

    metadata          JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_assets_lecture ON lecture_assets (lecture_id, sort_order, captured_at_ms);
CREATE INDEX idx_assets_type    ON lecture_assets (lecture_id, asset_type);

-- ─────────────────────────────────────────────────────────────────────────
-- pipeline execution
-- ─────────────────────────────────────────────────────────────────────────

CREATE TABLE processing_runs (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id     UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    door           TEXT NOT NULL,
    provider       TEXT NOT NULL,            -- mock | local | gemini
    current_stage  TEXT,
    stage_states   JSONB NOT NULL DEFAULT '{}'::JSONB,
        -- { "transcribe": {"state":"done","ms":112000},
        --   "read_board": {"state":"running","done":14,"total":19} }
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at    TIMESTAMPTZ,
    resumed_count  SMALLINT NOT NULL DEFAULT 0,
    error          JSONB NOT NULL DEFAULT '{}'::JSONB
);
CREATE INDEX idx_runs_lecture ON processing_runs (lecture_id, started_at DESC);

-- ─────────────────────────────────────────────────────────────────────────
-- the Moment — the unit everything else cites
-- ─────────────────────────────────────────────────────────────────────────

CREATE TABLE lecture_moments (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id          UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    sequence_no         INTEGER NOT NULL CHECK (sequence_no >= 0),
    start_ms            INTEGER NOT NULL CHECK (start_ms >= 0),
    end_ms              INTEGER NOT NULL CHECK (end_ms > start_ms),

    original_transcript TEXT NOT NULL DEFAULT '',
    ocr_text            TEXT,
    formula_latex       TEXT,
    topic_label         TEXT,
    key_takeaway        TEXT,
    asset_ids           UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],

    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE (lecture_id, sequence_no),
    CONSTRAINT moment_duration_20_to_60s
        CHECK (end_ms - start_ms BETWEEN 20000 AND 60000)
);
CREATE INDEX idx_moments_lecture_time ON lecture_moments (lecture_id, start_ms);

CREATE TABLE translations (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    moment_id     UUID NOT NULL REFERENCES lecture_moments(id) ON DELETE CASCADE,
    language      TEXT NOT NULL CHECK (language IN ('en','hi','bn','ar')),
    text          TEXT NOT NULL,
    translated_ocr TEXT,
    explanation_line TEXT,          -- plain-language line under a restored formula
    provider      TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (moment_id, language)
);
CREATE INDEX idx_translations_language ON translations (language);

-- ─────────────────────────────────────────────────────────────────────────
-- the two trust tables
-- ─────────────────────────────────────────────────────────────────────────

-- One row per ambiguous term per lecture. UNIQUE is what "locked
-- lecture-wide" means in practice: the term cannot resolve two ways.
CREATE TABLE sense_decisions (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id    UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    term          TEXT NOT NULL,
    chosen_sense  TEXT NOT NULL,               -- e.g. "computing: topmost node of a tree"
    keep_source_term BOOLEAN NOT NULL DEFAULT TRUE,
    rejected      JSONB NOT NULL DEFAULT '[]'::JSONB,  -- ["जड़ (plant root)","वर्गमूल"]
    evidence      TEXT NOT NULL,               -- "board showed a tree diagram at 07:05"
    evidence_asset_id UUID REFERENCES lecture_assets(id) ON DELETE SET NULL,
    evidence_moment_id UUID REFERENCES lecture_moments(id) ON DELETE SET NULL,
    confidence    REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    resolved      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (lecture_id, term)
);
CREATE INDEX idx_senses_lecture ON sense_decisions (lecture_id);

-- One row per protected span per language. verified=false blocks display.
CREATE TABLE formula_records (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id    UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    moment_id     UUID NOT NULL REFERENCES lecture_moments(id) ON DELETE CASCADE,
    language      TEXT NOT NULL CHECK (language IN ('en','hi','bn','ar')),
    token         TEXT NOT NULL,               -- <FORMULA_01>
    span_type     TEXT NOT NULL CHECK (span_type IN ('formula','term','code','variable')),
    original      TEXT NOT NULL,
    restored      TEXT NOT NULL,
    verified      BOOLEAN NOT NULL,            -- original = restored, byte for byte
    checked_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (moment_id, language, token)
);
CREATE INDEX idx_formulas_unverified ON formula_records (lecture_id) WHERE verified = FALSE;

-- ─────────────────────────────────────────────────────────────────────────
-- study material
-- ─────────────────────────────────────────────────────────────────────────

CREATE TABLE notes (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id            UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    language              TEXT NOT NULL CHECK (language IN ('en','hi','bn','ar')),
    persona               TEXT NOT NULL,       -- one of nine, or 'neutral'
    overview              TEXT NOT NULL DEFAULT '',
    topic_wise_key_points JSONB NOT NULL DEFAULT '[]'::JSONB,
    glossary              JSONB NOT NULL DEFAULT '[]'::JSONB,
    recap                 TEXT NOT NULL DEFAULT '',
    source_moment_ids     UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (lecture_id, language, persona)
);
CREATE INDEX idx_notes_lookup ON notes (lecture_id, language, persona);

CREATE TABLE knowledge_chunks (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id       UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    moment_id        UUID NOT NULL REFERENCES lecture_moments(id) ON DELETE CASCADE,
    language         TEXT NOT NULL CHECK (language IN ('en','hi','bn','ar')),
    chunk_index      SMALLINT NOT NULL CHECK (chunk_index >= 0),
    content          TEXT NOT NULL CHECK (char_length(content) > 0),
    start_ms         INTEGER NOT NULL,
    end_ms           INTEGER NOT NULL CHECK (end_ms >= start_ms),
    source_asset_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    embedding        vector(384) NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (moment_id, language, chunk_index)
);
-- lecture_id leads the index because every query filters by it first. See note 1.
CREATE INDEX idx_chunks_lecture ON knowledge_chunks (lecture_id, language);
CREATE INDEX idx_chunks_vector  ON knowledge_chunks
    USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

CREATE TABLE questions (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id       UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    language         TEXT NOT NULL CHECK (language IN ('en','hi','bn','ar')),
    intent           TEXT NOT NULL,            -- which serving node handled it
    question_text    TEXT NOT NULL CHECK (char_length(question_text) BETWEEN 1 AND 2000),
    answer_text      TEXT NOT NULL DEFAULT '',
    grounded         BOOLEAN NOT NULL DEFAULT FALSE,
    refusal_reason   TEXT,
    cited_moment_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    persona_applied  TEXT,
    provider         TEXT NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_questions_lecture ON questions (lecture_id, created_at DESC);
CREATE INDEX idx_questions_user    ON questions (user_id, created_at DESC);

-- ─────────────────────────────────────────────────────────────────────────
-- accountability
-- ─────────────────────────────────────────────────────────────────────────

CREATE TABLE quality_flags (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id  UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    moment_id   UUID REFERENCES lecture_moments(id) ON DELETE CASCADE,
    stage       TEXT NOT NULL,
    code        TEXT NOT NULL,      -- FORMULA_MISMATCH · OCR_LOW_CONFIDENCE · SENSE_UNRESOLVED
    severity    TEXT NOT NULL CHECK (severity IN ('info','warning','blocking')),
    message     TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_flags_lecture ON quality_flags (lecture_id, severity);

CREATE TABLE audit_events (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id     UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_role   TEXT,
    action       TEXT NOT NULL,
    target_type  TEXT,
    target_id    UUID,
    request_id   UUID,
    outcome      TEXT NOT NULL CHECK (outcome IN ('allow','deny','error')),
    detail       JSONB NOT NULL DEFAULT '{}'::JSONB,   -- never media, tokens or full Q&A
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_actor  ON audit_events (actor_id, created_at DESC);
CREATE INDEX idx_audit_target ON audit_events (target_type, target_id, created_at DESC);
```

---

## Three choices worth defending

**1. pgvector, not a separate vector store.** A Moment, its citation metadata, its chunk and its embedding are written in one transaction. A separate vector database would add duplicate identifiers, a synchronisation job, another service to host, and — critically — a second access-control boundary. Retrieval must be scoped to an authorised `lecture_id` before similarity search; with the vectors in the same database that scoping is an ordinary `WHERE` clause on an indexed column rather than a filter applied to results after the fact.

**2. `sense_decisions` is a table, not a JSON blob.** It is queryable, auditable, and uniquely constrained per `(lecture_id, term)` — which is the enforcement mechanism for "locked lecture-wide". A blob could silently hold two contradictory decisions for *root*. A judge will ask how the meaning was chosen; the answer is one row containing the chosen sense, the rejected alternatives, the evidence string and the asset that produced it.

**3. There is no approval, review or publish column.** This is deliberate and is the architecture, not an omission. `verify_publish` writes `processing_status` and `published_at` itself. Correctness is carried by `formula_records.verified` and `quality_flags.severity = 'blocking'`, both machine-written. Adding a human approval state would reintroduce exactly the teacher effort the product exists to remove.

## Deletion

Deleting a lecture cascades to assets, runs, moments, translations, sense decisions, formula records, notes, chunks, questions and flags. Object-store deletion sits outside the SQL transaction, so it runs through a retry job. An audit event is written before deletion and deliberately survives it, containing identifiers only — never content.
