from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .langdetect import detect_language
from .rules import split_sentences
from .schemas import Readability, SimplifyRequest, SimplifyResponse
from .simplifier import load_engine

state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    state["engine"] = load_engine()
    yield


app = FastAPI(title="Trilingual Text Simplifier", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _wps(text: str) -> float:
    sents = split_sentences(text)
    return round(len(text.split()) / max(len(sents), 1), 1)


def _run(text: str, lang: str | None, ocr_text: str | None = None) -> SimplifyResponse:
    text = text.strip()
    if not text:
        raise HTTPException(422, "No text found.")
    lang = lang or detect_language(text)
    out = state["engine"].simplify(text, lang)
    return SimplifyResponse(
        language=lang, original=text, simplified=out, engine=state["engine"].name,
        readability=Readability(words_per_sentence_before=_wps(text),
                                words_per_sentence_after=_wps(out)),
        ocr_text=ocr_text,
    )


@app.get("/health")
def health():
    return {"status": "ok", "engine": state["engine"].name}


@app.post("/simplify", response_model=SimplifyResponse)
def simplify(req: SimplifyRequest):
    return _run(req.text, req.lang)


@app.post("/ocr-simplify", response_model=SimplifyResponse)
async def ocr_simplify(image: UploadFile = File(...)):
    from .ocr import image_to_text

    data = await image.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, "Image too large (max 10 MB).")
    try:
        text = image_to_text(data)
    except Exception as exc:
        raise HTTPException(500, f"OCR failed: {exc}")
    return _run(text, None, ocr_text=text)
