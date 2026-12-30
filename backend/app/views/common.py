"""Views = the JSON shapes the API returns (the 'V' of MVC). Pydantic validates both directions."""
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class Tri(BaseModel):
    """One piece of text in the three languages the whole product speaks."""
    ur: str = ""   # Urdu script
    ro: str = ""   # Roman Urdu
    en: str = ""   # English
