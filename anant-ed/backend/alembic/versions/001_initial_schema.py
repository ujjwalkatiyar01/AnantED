"""Initial schema — the full DDL from docs/03-DATA-MODEL.md, verbatim in
intent. Postgres-only: pgvector and pgcrypto are required. Tests do not run
migrations; they create tables from the ORM metadata on SQLite.

Revision ID: 001
Revises:
Create Date: 2026-08-13
"""

from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None

_DDL = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email              TEXT NOT NULL UNIQUE,
    display_name       TEXT NOT NULL,
    role               TEXT NOT NULL CHECK (role IN ('teacher','student')),
    preferred_language TEXT NOT NULL DEFAULT 'en'
                       CHECK (preferred_language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    password_hash      TEXT NOT NULL DEFAULT '',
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

CREATE TABLE lectures (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    teacher_id        UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    class_code        TEXT NOT NULL,
    title             TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
    input_door        TEXT NOT NULL CHECK (input_door IN
                          ('video','transcript','transcript_with_boards')),
    source_language   TEXT NOT NULL DEFAULT 'en'
                      CHECK (source_language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    target_languages  TEXT[] NOT NULL DEFAULT ARRAY['en']::TEXT[]
                      CHECK (target_languages <@ ARRAY['en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr']::TEXT[]),
    duration_ms       INTEGER CHECK (duration_ms IS NULL OR duration_ms >= 0),
    processing_status TEXT NOT NULL DEFAULT 'UPLOADED'
                      CHECK (processing_status IN
                          ('UPLOADED','PROCESSING','READY','PARTIAL','FAILED')),
    has_board         BOOLEAN NOT NULL DEFAULT FALSE,
    has_visuals       BOOLEAN NOT NULL DEFAULT FALSE,
    has_timestamps    BOOLEAN NOT NULL DEFAULT FALSE,
    published_at      TIMESTAMPTZ,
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
    storage_key       TEXT NOT NULL UNIQUE,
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

CREATE TABLE processing_runs (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id     UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    door           TEXT NOT NULL,
    provider       TEXT NOT NULL,
    current_stage  TEXT,
    stage_states   JSONB NOT NULL DEFAULT '{}'::JSONB,
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at    TIMESTAMPTZ,
    resumed_count  SMALLINT NOT NULL DEFAULT 0,
    error          JSONB NOT NULL DEFAULT '{}'::JSONB
);
CREATE INDEX idx_runs_lecture ON processing_runs (lecture_id, started_at DESC);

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
    language      TEXT NOT NULL CHECK (language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    text          TEXT NOT NULL,
    translated_ocr TEXT,
    explanation_line TEXT,
    provider      TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (moment_id, language)
);
CREATE INDEX idx_translations_language ON translations (language);

CREATE TABLE sense_decisions (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id    UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    term          TEXT NOT NULL,
    chosen_sense  TEXT NOT NULL,
    keep_source_term BOOLEAN NOT NULL DEFAULT TRUE,
    rejected      JSONB NOT NULL DEFAULT '[]'::JSONB,
    evidence      TEXT NOT NULL,
    evidence_asset_id UUID REFERENCES lecture_assets(id) ON DELETE SET NULL,
    evidence_moment_id UUID REFERENCES lecture_moments(id) ON DELETE SET NULL,
    confidence    REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    resolved      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (lecture_id, term)
);
CREATE INDEX idx_senses_lecture ON sense_decisions (lecture_id);

CREATE TABLE formula_records (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id    UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    moment_id     UUID NOT NULL REFERENCES lecture_moments(id) ON DELETE CASCADE,
    language      TEXT NOT NULL CHECK (language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    token         TEXT NOT NULL,
    span_type     TEXT NOT NULL CHECK (span_type IN ('formula','term','code','variable')),
    original      TEXT NOT NULL,
    restored      TEXT NOT NULL,
    verified      BOOLEAN NOT NULL,
    checked_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (moment_id, language, token)
);
CREATE INDEX idx_formulas_unverified ON formula_records (lecture_id) WHERE verified = FALSE;

CREATE TABLE notes (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id            UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    language              TEXT NOT NULL CHECK (language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    persona               TEXT NOT NULL,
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
    language         TEXT NOT NULL CHECK (language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    chunk_index      SMALLINT NOT NULL CHECK (chunk_index >= 0),
    content          TEXT NOT NULL CHECK (char_length(content) > 0),
    start_ms         INTEGER NOT NULL,
    end_ms           INTEGER NOT NULL CHECK (end_ms >= start_ms),
    source_asset_ids UUID[] NOT NULL DEFAULT ARRAY[]::UUID[],
    embedding        vector(384) NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (moment_id, language, chunk_index)
);
CREATE INDEX idx_chunks_lecture ON knowledge_chunks (lecture_id, language);
CREATE INDEX idx_chunks_vector  ON knowledge_chunks
    USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

CREATE TABLE questions (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id       UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    language         TEXT NOT NULL CHECK (language IN ('en','hi','bn','mr','gu','te','ta','pa','ar','zh','ja','ko','es','fr')),
    intent           TEXT NOT NULL,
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

CREATE TABLE quality_flags (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lecture_id  UUID NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
    moment_id   UUID REFERENCES lecture_moments(id) ON DELETE CASCADE,
    stage       TEXT NOT NULL,
    code        TEXT NOT NULL,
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
    detail       JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_actor  ON audit_events (actor_id, created_at DESC);
CREATE INDEX idx_audit_target ON audit_events (target_type, target_id, created_at DESC);
"""

_TABLES = [
    "audit_events", "quality_flags", "questions", "knowledge_chunks", "notes",
    "formula_records", "sense_decisions", "translations", "lecture_moments",
    "processing_runs", "lecture_assets", "lectures", "enrollments", "users",
]


def upgrade() -> None:
    for statement in _DDL.split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    for table in _TABLES:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
