"""Lecture lifecycle: create (the ONE teacher action), list, get, delete.
There is no publish, approve or review endpoint — deliberately."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, File, Form, UploadFile
from sqlalchemy import delete as sa_delete, func, select

from app.api.deps import CurrentUser, DbDep, TeacherUser
from app.core.audit import write_audit
from app.core.config import get_settings
from app.core.errors import (
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    UnsupportedMediaError,
    ValidationApiError,
)
from app.core.permissions import authorize_lecture_access
from app.core.rate_limit import check_upload
from app.db.models.formula_record import FormulaRecord
from app.db.models.lecture import Lecture
from app.db.models.note import Note
from app.db.models.asset import LectureAsset
from app.db.models.quality_flag import QualityFlag
from app.db.models.sense_decision import SenseDecision
from app.db.models.translation import Translation
from app.db.models.moment import LectureMoment
from app.db.repositories import enrollment_repo, lecture_repo
from app.jobs.runner import lecture_dir, start_pipeline_task
from app.jobs.stages import InputDoor
from app.services.media import IMAGE_MIMES, VIDEO_MIMES, looks_like_text, sniff_mime
from app.services.storage import get_storage

router = APIRouter(prefix="/lectures", tags=["lectures"])

_DOOR_ALIASES = {
    "video": InputDoor.VIDEO,
    "transcript": InputDoor.TRANSCRIPT,
    "transcriptWithBoards": InputDoor.TRANSCRIPT_WITH_BOARDS,
    "transcript_with_boards": InputDoor.TRANSCRIPT_WITH_BOARDS,
}


async def _read_limited(upload: UploadFile, max_mb: int) -> bytes:
    limit = max_mb * 1024 * 1024
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise PayloadTooLargeError(f"File exceeds {max_mb} MB.")
    if not data:
        raise ValidationApiError("Empty file.")
    return data


@router.post("", status_code=201)
async def create_lecture(
    db: DbDep,
    teacher: TeacherUser,
    title: str = Form(min_length=1, max_length=200),
    classCode: str = Form(min_length=1, max_length=40),
    inputDoor: str = Form(),
    sourceLanguage: str = Form(default="en"),
    targetLanguages: str = Form(default='["en"]'),
    media: UploadFile | None = File(default=None),
    transcript: UploadFile | None = File(default=None),
    boards: list[UploadFile] = File(default=[]),
) -> dict:
    s = get_settings()
    check_upload(str(teacher.id), s.UPLOADS_PER_HOUR)

    door = _DOOR_ALIASES.get(inputDoor)
    if door is None:
        raise ValidationApiError("inputDoor must be video, transcript or transcriptWithBoards.")
    if sourceLanguage not in s.supported_languages:
        raise ValidationApiError("Unsupported source language.")
    try:
        targets = json.loads(targetLanguages)
        assert isinstance(targets, list) and targets
        assert all(t in s.supported_languages for t in targets)
    except (json.JSONDecodeError, AssertionError):
        raise ValidationApiError(
            f"targetLanguages must be a JSON array of: {', '.join(s.supported_languages)}."
        )

    if not await enrollment_repo.teacher_owns_class(db, teacher.id, classCode):
        raise ForbiddenError("Not a class you own.")

    # --- door/file matching and magic-byte validation -----------------------
    if door == InputDoor.VIDEO:
        if media is None:
            raise ValidationApiError("Door 'video' requires a media file.")
    else:
        if transcript is None:
            raise ValidationApiError("Transcript doors require a transcript file.")
        if door == InputDoor.TRANSCRIPT_WITH_BOARDS and not boards:
            raise ValidationApiError("This door requires 1-3 board images.")
    if door == InputDoor.TRANSCRIPT_WITH_BOARDS and len(boards) > s.MAX_BOARD_IMAGES:
        raise ValidationApiError(f"At most {s.MAX_BOARD_IMAGES} board images.")

    storage = get_storage()
    lecture_id = uuid.uuid4()
    ldir = lecture_dir(str(lecture_id))
    meta: dict = {}
    assets: list[LectureAsset] = []

    if media is not None:
        data = await _read_limited(media, s.MAX_VIDEO_MB)
        sniffed = sniff_mime(data[:64])
        if sniffed not in VIDEO_MIMES:
            raise UnsupportedMediaError("Not a recognised video file (magic-byte check).")
        key = storage.save_bytes(data, "mp4")
        source_path = ldir / "source.mp4"
        source_path.write_bytes(data)
        meta["source_path"] = str(source_path)
        assets.append(LectureAsset(
            lecture_id=lecture_id, asset_type="SOURCE_VIDEO", storage_key=key,
            original_filename=media.filename, mime_type=sniffed, byte_size=len(data),
        ))

    if transcript is not None:
        data = await _read_limited(transcript, s.MAX_TRANSCRIPT_MB)
        if not looks_like_text(data[:4096]):
            raise UnsupportedMediaError("Transcript must be UTF-8 text (.srt/.vtt/.txt).")
        key = storage.save_bytes(data, "txt")
        t_path = ldir / "transcript.txt"
        t_path.write_bytes(data)
        meta["transcript_path"] = str(t_path)
        meta["transcript_filename"] = transcript.filename or ""
        assets.append(LectureAsset(
            lecture_id=lecture_id, asset_type="TRANSCRIPT_FILE", storage_key=key,
            original_filename=transcript.filename, mime_type="text/plain", byte_size=len(data),
        ))

    frames_meta = []
    for i, board in enumerate(boards):
        data = await _read_limited(board, s.MAX_IMAGE_MB)
        sniffed = sniff_mime(data[:16])
        if sniffed not in IMAGE_MIMES:
            raise UnsupportedMediaError("Board images must be JPEG or PNG (magic-byte check).")
        key = storage.save_bytes(data, "jpg")
        b_path = ldir / f"board_{i}.jpg"
        b_path.write_bytes(data)
        asset_id = uuid.uuid4()
        assets.append(LectureAsset(
            id=asset_id, lecture_id=lecture_id, asset_type="BOARD_PHOTO",
            storage_key=key, original_filename=board.filename,
            mime_type=sniffed, byte_size=len(data), sort_order=i,
        ))
        frames_meta.append({"asset_id": str(asset_id), "path": str(b_path), "captured_at_ms": 0})
    if frames_meta:
        meta["frames"] = frames_meta

    lecture = Lecture(
        id=lecture_id,
        teacher_id=teacher.id,
        class_code=classCode,
        title=title,
        input_door=door.value,
        source_language=sourceLanguage,
        target_languages=targets,
        processing_status="UPLOADED",
    )
    db.add(lecture)
    for a in assets:
        db.add(a)
    await write_audit(db, actor_id=str(teacher.id), actor_role="teacher",
                      action="lecture.create", target_type="lecture",
                      target_id=str(lecture_id))
    await db.commit()

    (ldir / "input.json").write_text(json.dumps(meta))
    start_pipeline_task(str(lecture_id))  # background; this route returns now

    return {
        "id": str(lecture_id),
        "title": title,
        "inputDoor": inputDoor,
        "processingStatus": "UPLOADED",
        "statusUrl": f"/api/v1/lectures/{lecture_id}/status",
    }


def _detail_line(lecture: Lecture, translated: set[str]) -> str:
    if lecture.processing_status == "READY":
        return "All languages ready"
    if lecture.processing_status == "FAILED":
        return "Processing failed"
    pending = [l for l in (lecture.target_languages or []) if l not in translated
               and l != lecture.source_language]
    ready = [l for l in (lecture.target_languages or []) if l in translated]
    if pending and ready:
        return f"{', '.join(ready)} ready · {', '.join(pending)} translating"
    if pending:
        return f"Translating {', '.join(pending)}"
    return "Processing"


@router.get("")
async def list_lectures(
    db: DbDep, user: CurrentUser,
    cursor: str | None = None, limit: int = 20, status: str | None = None,
) -> dict:
    limit = max(1, min(limit, 50))
    lectures = await lecture_repo.list_for_user(db, user, status=status, limit=limit, cursor=cursor)

    items = []
    for lec in lectures:
        translated = set(
            lang for (lang,) in (await db.execute(
                select(Translation.language)
                .join(LectureMoment, Translation.moment_id == LectureMoment.id)
                .where(LectureMoment.lecture_id == lec.id).distinct()
            )).all()
        )
        items.append({
            "id": str(lec.id),
            "title": lec.title,
            "processingStatus": lec.processing_status,
            "durationMs": lec.duration_ms,
            "targetLanguages": lec.target_languages,
            "capabilities": {
                "hasBoard": lec.has_board,
                "hasVisuals": lec.has_visuals,
                "hasTimestamps": lec.has_timestamps,
            },
            "momentsCount": await lecture_repo.moments_count(db, lec.id),
            "publishedAt": lec.published_at.isoformat() if lec.published_at else None,
            "detail": _detail_line(lec, translated),
        })
    next_cursor = lectures[-1].created_at.isoformat() if len(lectures) == limit else None
    return {"items": items, "nextCursor": next_cursor}


@router.get("/{lecture_id}")
async def get_lecture(lecture_id: str, db: DbDep, user: CurrentUser) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")

    translated = set(
        lang for (lang,) in (await db.execute(
            select(Translation.language)
            .join(LectureMoment, Translation.moment_id == LectureMoment.id)
            .where(LectureMoment.lecture_id == lecture.id).distinct()
        )).all()
    )
    notes_langs = set(
        lang for (lang,) in (await db.execute(
            select(Note.language).where(Note.lecture_id == lecture.id).distinct()
        )).all()
    )
    verified = (await db.execute(
        select(func.count(FormulaRecord.id)).where(
            FormulaRecord.lecture_id == lecture.id, FormulaRecord.verified.is_(True))
    )).scalar_one()
    withheld = (await db.execute(
        select(func.count(FormulaRecord.id)).where(
            FormulaRecord.lecture_id == lecture.id, FormulaRecord.verified.is_(False))
    )).scalar_one()
    senses = (await db.execute(
        select(func.count(SenseDecision.id)).where(SenseDecision.lecture_id == lecture.id)
    )).scalar_one()
    boards_bad = (await db.execute(
        select(func.count(QualityFlag.id)).where(
            QualityFlag.lecture_id == lecture.id, QualityFlag.code == "OCR_LOW_CONFIDENCE")
    )).scalar_one()

    return {
        "id": str(lecture.id),
        "title": lecture.title,
        "sourceLanguage": lecture.source_language,
        "processingStatus": lecture.processing_status,
        "durationMs": lecture.duration_ms,
        "momentsCount": await lecture_repo.moments_count(db, lecture.id),
        "capabilities": {
            "hasBoard": lecture.has_board,
            "hasVisuals": lecture.has_visuals,
            "hasTimestamps": lecture.has_timestamps,
        },
        "availableLanguages": [
            {"code": lang, "notesReady": lang in notes_langs, "translationReady": lang in translated}
            for lang in (lecture.target_languages or [])
        ],
        "quality": {
            "formulasVerified": verified,
            "formulasWithheld": withheld,
            "sensesLocked": senses,
            "boardsUnreadable": boards_bad,
        },
    }


@router.delete("/{lecture_id}", status_code=204)
async def delete_lecture(lecture_id: str, db: DbDep, teacher: TeacherUser) -> None:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, teacher, lecture, "manage")

    # the audit event is written first and survives the deletion
    await write_audit(db, actor_id=str(teacher.id), actor_role="teacher",
                      action="lecture.delete", target_type="lecture",
                      target_id=str(lecture.id))

    keys = [
        k for (k,) in (await db.execute(
            select(LectureAsset.storage_key).where(LectureAsset.lecture_id == lecture.id)
        )).all()
    ]
    # explicit child deletes: SQLite in tests does not enforce FK cascades
    for model in (FormulaRecord, SenseDecision, QualityFlag):
        await db.execute(sa_delete(model).where(model.lecture_id == lecture.id))
    moment_ids = select(LectureMoment.id).where(LectureMoment.lecture_id == lecture.id)
    await db.execute(sa_delete(Translation).where(Translation.moment_id.in_(moment_ids)))
    from app.db.models.chunk import KnowledgeChunk
    from app.db.models.question import Question
    for model in (KnowledgeChunk, Question, Note, LectureMoment, LectureAsset):
        await db.execute(sa_delete(model).where(model.lecture_id == lecture.id))
    from app.db.models.processing_run import ProcessingRun
    await db.execute(sa_delete(ProcessingRun).where(ProcessingRun.lecture_id == lecture.id))
    await db.delete(lecture)
    await db.commit()

    # object-store deletion outside the SQL transaction; best-effort retry job
    storage = get_storage()
    for key in keys:
        try:
            storage.delete(key)
        except OSError:
            pass
