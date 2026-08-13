"""Declarative base and cross-dialect column types.

Production is PostgreSQL 15 + pgvector. Tests run on SQLite so the suite needs
no running database. The three types below pick the right implementation per
dialect; behaviour is identical from the model's point of view.
"""

from __future__ import annotations

import json
import uuid

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

try:  # pgvector is only importable where installed; SQLite never needs it
    from pgvector.sqlalchemy import Vector as PgVector
except ImportError:  # pragma: no cover
    PgVector = None

EMBEDDING_DIM = 384


class Base(DeclarativeBase):
    pass


class GUID(TypeDecorator):
    """UUID on Postgres, CHAR(36) elsewhere. Always returns uuid.UUID."""

    impl = sa.CHAR(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.UUID(as_uuid=True))
        return dialect.type_descriptor(sa.CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


class JSONX(TypeDecorator):
    """JSONB on Postgres, JSON elsewhere."""

    impl = sa.JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.JSONB())
        return dialect.type_descriptor(sa.JSON())


class StrList(TypeDecorator):
    """TEXT[] on Postgres, JSON-encoded list elsewhere. UUIDs stored as str."""

    impl = sa.Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.ARRAY(sa.Text()))
        return dialect.type_descriptor(sa.Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            value = []
        value = [str(v) for v in value]
        if dialect.name == "postgresql":
            return value
        return json.dumps(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return []
        if dialect.name == "postgresql":
            return list(value)
        return json.loads(value)


class Embedding(TypeDecorator):
    """vector(384) on Postgres (pgvector), JSON list elsewhere.

    On SQLite similarity is computed in Python by app/services/retrieval.py;
    on Postgres it is a cosine-distance ORDER BY against the HNSW index.
    """

    impl = sa.Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql" and PgVector is not None:
            return dialect.type_descriptor(PgVector(EMBEDDING_DIM))
        return dialect.type_descriptor(sa.Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql" and PgVector is not None:
            return value
        return json.dumps(list(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql" and PgVector is not None:
            return list(value)
        return json.loads(value)
