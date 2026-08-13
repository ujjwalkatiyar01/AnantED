"""Audit trail writer.

Identifiers only — never media, tokens, or full question text. Written before
destructive actions so the event survives the deletion it records.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.audit_event import AuditEvent


async def write_audit(
    db: AsyncSession,
    *,
    actor_id: str | None,
    actor_role: str | None,
    action: str,
    target_type: str | None = None,
    target_id: str | None = None,
    request_id: str | None = None,
    outcome: str = "allow",
    detail: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            id=uuid.uuid4(),
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            target_type=target_type,
            target_id=target_id,
            request_id=request_id,
            outcome=outcome,
            detail=detail or {},
        )
    )
    await db.flush()
