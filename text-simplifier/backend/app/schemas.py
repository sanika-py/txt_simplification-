from typing import Literal, Optional

from pydantic import BaseModel, Field

Lang = Literal["en", "hi", "mr"]


class SimplifyRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    lang: Optional[Lang] = None  # auto-detected when omitted


class Readability(BaseModel):
    words_per_sentence_before: float
    words_per_sentence_after: float


class SimplifyResponse(BaseModel):
    language: Lang
    original: str
    simplified: str
    engine: str
    readability: Readability
    ocr_text: Optional[str] = None
