from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from ..controllers import document_controller as ctl
from ..core.database import get_db
from ..core.deps import get_current_user
from ..core.middleware import rate_limit
from ..models import User
from ..services.ai_gemini import SAMPLE_KINDS, check_key, demo_result
from ..views.document import DocumentListItem, DocumentOut, ExplainResult, QuotaOut, TranslateIn

router = APIRouter(tags=["documents"])


def own_gemini_key(x_gemini_key: str | None = Header(default=None)) -> str | None:
    """Optional "bring your own key": the reader's Gemini key, sent per request and never stored on the server."""
    k = (x_gemini_key or "").strip()
    if not k:
        return None
    if not (20 <= len(k) <= 200) or not k.isascii() or any(c.isspace() for c in k):
        raise HTTPException(400, "own_key_invalid")
    return k


@router.get("/samples/{kind}", response_model=ExplainResult)
async def sample(kind: str):
    """Public (no login): the bundled demo papers (English bill/lab/book, Arabic bill, French bill), so visitors can try the product first."""
    if kind not in SAMPLE_KINDS:
        raise HTTPException(404, "not_found")
    return demo_result(kind)


@router.post("/documents", response_model=DocumentOut, status_code=201,
             dependencies=[Depends(rate_limit("upload", 10, 60))])
async def upload(file: UploadFile = File(...), hint: str = Form(default=""),
                 user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
                 own_key: str | None = Depends(own_gemini_key)):
    raw = await file.read()
    doc = await ctl.explain_upload(db, user, raw, hint[:10], own_key)
    return doc


@router.post("/documents/check-key", status_code=204, dependencies=[Depends(rate_limit("checkkey", 10, 60))])
async def check_own_key(user: User = Depends(get_current_user), own_key: str | None = Depends(own_gemini_key)):
    """Tests the reader's own Gemini key before the browser saves it (204 = it works)."""
    if not own_key:
        raise HTTPException(400, "own_key_invalid")
    await check_key(own_key)


@router.get("/documents", response_model=list[DocumentListItem])
async def my_documents(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await ctl.list_for(db, user)


@router.get("/documents/quota", response_model=QuotaOut)
async def my_quota(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    used, limit = await ctl.quota(db, user)
    return QuotaOut(used=used, limit=limit)


@router.get("/documents/{doc_id}", response_model=DocumentOut)
async def one_document(doc_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await ctl.get_owned(db, user, doc_id)


@router.post("/documents/{doc_id}/translate", response_model=ExplainResult,
             dependencies=[Depends(rate_limit("translate", 20, 60))])
async def translate_document(doc_id: int, body: TranslateIn, user: User = Depends(get_current_user),
                             db: AsyncSession = Depends(get_db), own_key: str | None = Depends(own_gemini_key)):
    """The same paper in one more language (Arabic, Chinese, Hindi, Spanish...). Not counted in the monthly quota."""
    return await ctl.translate_owned(db, user, doc_id, body.lang, own_key)


@router.delete("/documents/{doc_id}", status_code=204)
async def remove_document(doc_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await ctl.delete_owned(db, user, doc_id)
