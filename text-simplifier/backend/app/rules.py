"""Rule-based simplifier: used as a fallback when no trained model is loaded.

Two steps: (1) swap hard words for easy ones, (2) split long sentences.
Always safe, instant, and needs no GPU.
"""
import re

LEXICON = {
    "en": {
        "utilize": "use", "utilise": "use", "commence": "start", "purchase": "buy",
        "assist": "help", "assistance": "help", "demonstrate": "show",
        "approximately": "about", "numerous": "many", "subsequently": "later",
        "obtain": "get", "require": "need", "requires": "needs", "required": "needed",
        "additional": "more", "sufficient": "enough", "individuals": "people",
        "endeavor": "try", "endeavored": "tried", "facilitate": "help",
        "terminate": "end", "attempt": "try", "regarding": "about",
        "prior to": "before", "in order to": "to", "due to the fact that": "because",
        "a number of": "some", "however": "but", "therefore": "so",
        "consequently": "so", "nevertheless": "still", "commencing": "starting",
        "procurement": "buying", "magnitude": "size", "inform": "tell",
        "ascertain": "find out", "indicate": "show", "possess": "have",
        "residence": "home", "purchased": "bought", "commenced": "started",
    },
    "hi": {
        "उपयोग": "इस्तेमाल", "प्रारंभ": "शुरू", "क्रय": "खरीद", "सहायता": "मदद",
        "लगभग": "करीब", "अत्यधिक": "बहुत", "तथा": "और", "परंतु": "लेकिन",
        "अतः": "इसलिए", "आवश्यकता": "ज़रूरत", "आवश्यक": "ज़रूरी",
        "प्रयास": "कोशिश", "समाप्त": "खत्म", "उपलब्ध": "मौजूद", "अनेक": "कई",
        "व्यक्ति": "इंसान", "नागरिकों": "लोगों", "नागरिक": "आदमी",
        "चिकित्सक": "डॉक्टर", "औषधि": "दवा", "परामर्श": "सलाह",
        "निवास": "घर", "प्राप्त": "हासिल", "अथवा": "या", "किंतु": "लेकिन",
        "पश्चात": "बाद", "पूर्व": "पहले", "विद्यालय": "स्कूल",
    },
    "mr": {
        "उपयोग": "वापर", "प्रारंभ": "सुरुवात", "सहाय्य": "मदत", "सहाय्यासाठी": "मदतीसाठी",
        "अत्यंत": "खूप", "तसेच": "आणि", "परंतु": "पण", "आवश्यकता": "गरज",
        "आवश्यक": "गरजेचे", "अनेक": "खूप", "व्यक्ती": "माणूस",
        "नागरिकांच्या": "लोकांच्या", "नागरिक": "लोक", "शासनाने": "सरकारने",
        "शासन": "सरकार", "औषध": "औषध", "वैद्यकीय": "डॉक्टरांच्या", "अथवा": "किंवा",
        "किंवा": "किंवा", "प्रयत्न": "कोशिश", "निवास": "घर", "विद्यालय": "शाळा",
        "पश्चात": "नंतर", "पूर्वी": "आधी", "प्रारंभ": "सुरू",
    },
}

SPLITTERS = {
    "en": [r";\s+", r",\s+(?:and|but|while|whereas|which)\s+"],
    "hi": [r";\s+", r",\s+(?:और|लेकिन|जबकि|तथा|परंतु)\s+"],
    "mr": [r";\s+", r",\s+(?:आणि|पण|तर|परंतु)\s+"],
}

END = {"en": ".", "hi": "।", "mr": "."}
_SENT_SPLIT = re.compile(r"(?<=[.!?।])\s+")
_WB_L = r"(?<![\w\u0900-\u097F])"
_WB_R = r"(?![\w\u0900-\u097F])"


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text.strip())
    return [s for s in _SENT_SPLIT.split(text) if s]


def _swap_words(sentence: str, lang: str) -> str:
    # longest phrases first so "in order to" wins over "in"
    for hard in sorted(LEXICON[lang], key=len, reverse=True):
        easy = LEXICON[lang][hard]
        pattern = re.compile(_WB_L + re.escape(hard) + _WB_R, re.IGNORECASE)

        def repl(m, easy=easy):
            return easy.capitalize() if m.group(0)[:1].isupper() else easy

        sentence = pattern.sub(repl, sentence)
    return sentence


def _split_long(sentence: str, lang: str, max_words: int = 22) -> list[str]:
    if len(sentence.split()) <= max_words:
        return [sentence]
    body = sentence.rstrip(".!?।").strip()
    for pat in SPLITTERS[lang]:
        parts = re.split(pat, body, maxsplit=1)
        if len(parts) == 2 and all(len(p.split()) >= 4 for p in parts):
            return [p.strip() for p in parts]
    return [sentence]


def simplify_rules(text: str, lang: str) -> str:
    out = []
    for sent in split_sentences(text):
        sent = _swap_words(sent, lang)
        for piece in _split_long(sent, lang):
            piece = piece.strip().rstrip(".!?।").strip()
            if not piece:
                continue
            if lang == "en":
                piece = piece[0].upper() + piece[1:]
            out.append(piece + END[lang])
    return " ".join(out)
