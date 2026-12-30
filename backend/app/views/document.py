from datetime import datetime

from pydantic import BaseModel, ConfigDict

from .common import Tri


class Cell(BaseModel):
    """`o` = the text exactly as printed, ONLY when the paper is not English (then `en` is the English translation).
    For an English paper `o` is empty and `en` is the printed text."""
    en: str
    ur: str = ""
    ro: str = ""
    o: str | None = None


class Line(BaseModel):
    """One printed line/row of the original paper, in the original order.
    t: head | kv | total | para | eq | th | row   (decides how the frontend lays it out)"""
    t: str
    en: str = ""
    ur: str = ""
    ro: str = ""
    o: str | None = None        # printed text of a NON-English paper (see Cell); `en` is then the English translation
    vo: str | None = None       # printed value of a non-English paper
    ven: str | None = None      # value text (for kv/total rows): original/English, Urdu, Roman
    vur: str | None = None
    vro: str | None = None
    cols: list[Cell] | None = None
    flag: bool = False          # the paper itself flagged this row (e.g. lab "L"/"H")


class Term(BaseModel):
    term: Tri
    meaning: Tri


class Todo(BaseModel):
    label: Tri
    text: Tri


class ExplainResult(BaseModel):
    """What the AI (or the demo sample) returns and what we store."""
    doc_type: str = "other"
    src: str = "en"             # language printed on the paper (ISO code: en, ar, fr, ur...). Papers in other languages
                                # are translated into the reader's chosen language (Urdu / Roman Urdu / English)
    title: Tri
    lines: list[Line]
    summary: list[Tri]
    todo: Todo
    terms: list[Term] = []
    caution: Tri | None = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    doc_type: str
    title: str
    is_demo: bool
    created_at: datetime
    result: ExplainResult


class DocumentListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    doc_type: str
    title: str
    is_demo: bool
    created_at: datetime


class TranslateIn(BaseModel):
    lang: str               # a code from services.ai_gemini.LANGUAGES, e.g. "ar", "zh", "es"


class QuotaOut(BaseModel):
    used: int
    limit: int
