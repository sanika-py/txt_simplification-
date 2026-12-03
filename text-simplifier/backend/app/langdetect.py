"""Tiny script + keyword language detector for English / Hindi / Marathi.

Devanagari is shared by Hindi and Marathi, so we separate them with
common function words. This is a heuristic, not a trained classifier,
but it is fast, offline and works well on paragraph-length text.
"""
import re

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")
_LATIN = re.compile(r"[A-Za-z]")

_HI = {"है", "हैं", "और", "में", "का", "की", "के", "को", "नहीं", "था", "थे",
       "थी", "किया", "से", "पर", "यह", "वह", "ने", "लिए", "भी", "कि", "होता"}
_MR = {"आहे", "आहेत", "आणि", "मध्ये", "चा", "ची", "चे", "ला", "ना", "नाही",
       "होते", "होता", "केले", "झाले", "या", "त्या", "हे", "पण", "तर", "करू",
       "करतो", "करते", "साठी", "म्हणून", "की", "मी", "तुम्ही", "आम्ही"}
_MR_ONLY = {"आहे", "आहेत", "आणि", "नाही", "मध्ये", "साठी", "झाले", "केले", "पण"}
_HI_ONLY = {"है", "हैं", "और", "में", "नहीं", "किया", "लिए", "का", "के", "को"}

SUPPORTED = ("en", "hi", "mr")


def detect_language(text: str) -> str:
    dev = len(_DEVANAGARI.findall(text))
    lat = len(_LATIN.findall(text))
    if dev == 0 and lat == 0:
        return "en"
    if lat >= dev:
        return "en"
    tokens = re.findall(r"[\u0900-\u097F]+", text)
    hi = sum(t in _HI for t in tokens) + 2 * sum(t in _HI_ONLY for t in tokens)
    mr = sum(t in _MR for t in tokens) + 2 * sum(t in _MR_ONLY for t in tokens)
    return "mr" if mr > hi else "hi"
