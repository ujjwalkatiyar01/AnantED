"""Assets: add a board photo post-hoc, mint signed URLs, serve local blobs.

A permanent object URL never appears anywhere. The signed URL is minted only
after authorize_lecture_access, expires in SIGNED_URL_MINUTES, and the blob
route validates only the HMAC — it never needs a session, which is what makes
the URL safe to hand to an <img> tag.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbDep, TeacherUser
from app.core.config import get_settings
from app.core.errors import (
    NotFoundError,
    UnsupportedMediaError,
    ValidationApiError,
)
from app.core.permissions import authorize_lecture_access
from app.core.security import verify_blob_signature
from app.db.models.asset import LectureAsset
from app.db.repositories import asset_repo, lecture_repo
from app.services.media import IMAGE_MIMES, sniff_mime
from app.services.storage import get_storage

router = APIRouter(tags=["assets"])


@router.post("/lectures/{lecture_id}/assets", status_code=201)
async def add_board_photo(
    lecture_id: str, db: DbDep, teacher: TeacherUser,
    image: UploadFile = File(),
) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, teacher, lecture, "manage")

    s = get_settings()
    if await asset_repo.count_boards(db, lecture.id) >= s.MAX_BOARD_IMAGES:
        raise ValidationApiError(f"At most {s.MAX_BOARD_IMAGES} board images per lecture.")

    data = await image.read(s.MAX_IMAGE_MB * 1024 * 1024 + 1)
    if len(data) > s.MAX_IMAGE_MB * 1024 * 1024:
        raise ValidationApiError(f"Image exceeds {s.MAX_IMAGE_MB} MB.")
    mime = sniff_mime(data[:16])
    if mime not in IMAGE_MIMES:
        raise UnsupportedMediaError("Board images must be JPEG or PNG.")

    storage = get_storage()
    key = storage.save_bytes(data, "jpg")
    asset = LectureAsset(
        id=uuid.uuid4(), lecture_id=lecture.id, asset_type="BOARD_PHOTO",
        storage_key=key, original_filename=image.filename,
        mime_type=mime, byte_size=len(data),
    )
    db.add(asset)
    await db.commit()
    return {"assetId": str(asset.id)}


@router.get("/lectures/{lecture_id}/assets/{asset_id}/url")
async def signed_url(lecture_id: str, asset_id: str, db: DbDep, user: CurrentUser) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")
    asset = await asset_repo.get_in_lecture_or_404(db, lecture.id, asset_id)
    signed = get_storage().signed_url(asset.storage_key)
    return {
        "url": signed.url,
        "expiresAt": datetime.fromtimestamp(signed.expires_at, tz=timezone.utc).isoformat(),
        "contentType": asset.mime_type,
    }


@router.get("/blob/{storage_key}")
async def serve_blob(storage_key: str, exp: int, sig: str) -> FileResponse:
    if not verify_blob_signature(storage_key, exp, sig):
        raise NotFoundError()  # expired and invalid look identical
    try:
        path = get_storage().path_for(storage_key)
    except ValueError:
        raise NotFoundError()
    if not path.exists():
        raise NotFoundError()
    return FileResponse(path)
