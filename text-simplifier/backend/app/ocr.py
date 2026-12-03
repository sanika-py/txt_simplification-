"""Server-side OCR with Tesseract (English + Hindi + Marathi)."""
import io
import os

from PIL import Image, ImageOps


def image_to_text(data: bytes) -> str:
    import pytesseract

    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img).convert("L")
    img = ImageOps.autocontrast(img)
    if min(img.size) < 900:  # small photos OCR badly; upscale them
        scale = 900 / min(img.size)
        img = img.resize((int(img.width * scale), int(img.height * scale)))
    langs = os.getenv("OCR_LANGS", "eng+hin+mar")
    text = pytesseract.image_to_string(img, lang=langs, config="--psm 6")
    return " ".join(text.split())
