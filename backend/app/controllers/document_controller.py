import asyncio
import hashlib
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.redis import get_redis
from ..models import Document, User
from ..services import ai_gemini, upload_validation
from ..views.document import ExplainResult


def _month_start() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def quota(db: AsyncSession, user: User) -> tuple[int, int]:
    used = (await db.execute(select(func.count(Document.id)).where(
        Document.user_id == user.id, Document.created_at >= _month_start()))).scalar_one()
    return used, user.monthly_quota


async def explain_upload(db: AsyncSession, user: User, raw: bytes, hint: str, own_key: str | None = None) -> Document:
    # 1) validate + clean the file first: cheap checks before anything costs money
    jpeg = upload_validation.clean_image(raw)

    # 2) quota check (protects the free Gemini limit from one heavy user). Admins, and readers who bring their own
    #    Gemini key (their own limits), are unlimited.
    used, limit = await quota(db, user)
    if user.role != "admin" and not own_key and used >= limit:
        raise HTTPException(429, "quota_exceeded")

    # 3) cache: the same photo uploaded again costs no AI call. Key = hash of the cleaned image.
    r = get_redis()
    key = "doccache:" + hashlib.sha256(jpeg).hexdigest()
    cached = await r.get(key)
    if not cached:
        # Single-flight: if the same photo is already being processed (double tap, two tabs), wait for that
        # result instead of paying for a second AI call. SET NX = only one request gets the lock.
        lock = key + ":lock"
        if await r.set(lock, "1", nx=True, ex=90):
            try:
                result, is_demo = await ai_gemini.explain_image(jpeg, hint, own_key)
                if not is_demo:
                    await r.set(key, result.model_dump_json(), ex=86400)
            finally:
                await r.delete(lock)
        else:
            for _ in range(60):                       # wait up to ~60 s for the other request to finish
                await asyncio.sleep(1)
                cached = await r.get(key)
                if cached or not await r.exists(lock):
                    break
            if not cached:
                raise HTTPException(503, "ai_busy", headers={"Retry-After": "10"})
    if cached:
        result, is_demo = ExplainResult.model_validate_json(cached), False

    # 4) store only the translated result. The photo itself is dropped (privacy + free storage).
    doc = Document(user_id=user.id, doc_type=result.doc_type, title=result.title.ur or result.title.en,
                   result=result.model_dump(), is_demo=is_demo)
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc


async def get_owned(db: AsyncSession, user: User, doc_id: int) -> Document:
    """IDOR protection: a document is only returned if it belongs to the caller.
    We answer 404 (not 403) so attackers cannot even learn which ids exist."""
    doc = await db.get(Document, doc_id)
    if not doc or doc.user_id != user.id:
        raise HTTPException(404, "not_found")
    return doc


async def translate_owned(db: AsyncSession, user: User, doc_id: int, lang: str, own_key: str | None = None) -> ExplainResult:
    """A stored paper in one more language. Cached by content + language, so asking again costs no AI call."""
    if lang not in ai_gemini.LANGUAGES:
        raise HTTPException(422, "bad_language")
    doc = await get_owned(db, user, doc_id)
    result = ExplainResult.model_validate(doc.result)
    r = get_redis()
    key = "trcache:" + hashlib.sha256((lang + result.model_dump_json()).encode()).hexdigest()
    if cached := await r.get(key):
        return ExplainResult.model_validate_json(cached)
    out = await ai_gemini.translate(result, lang, own_key)
    await r.set(key, out.model_dump_json(), ex=7 * 86400)
    return out


async def list_for(db: AsyncSession, user: User, limit: int = 50) -> list[Document]:
    q = select(Document).where(Document.user_id == user.id).order_by(Document.created_at.desc()).limit(limit)
    return list((await db.execute(q)).scalars())


async def delete_owned(db: AsyncSession, user: User, doc_id: int) -> None:
    doc = await get_owned(db, user, doc_id)
    await db.delete(doc)
    await db.commit()
