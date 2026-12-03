"""Simplification engines: a fine-tuned mT5 model, with a rule-based fallback."""
import logging
import os
from typing import Protocol

from .rules import simplify_rules, split_sentences

log = logging.getLogger("simplifier")

LANG_NAME = {"en": "english", "hi": "hindi", "mr": "marathi"}


class Engine(Protocol):
    name: str

    def simplify(self, text: str, lang: str) -> str: ...


class RuleEngine:
    name = "rules"

    def simplify(self, text: str, lang: str) -> str:
        return simplify_rules(text, lang)


class ModelEngine:
    """Loads a seq2seq checkpoint produced by training/train.py."""

    name = "mt5"

    def __init__(self, model_dir: str):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_dir).to(self.device).eval()

    def simplify(self, text: str, lang: str) -> str:
        sentences = split_sentences(text) or [text]
        prompts = [f"simplify {LANG_NAME[lang]}: {s}" for s in sentences]
        outputs = []
        for i in range(0, len(prompts), 8):  # small batches keep RAM low
            batch = self.tok(prompts[i:i + 8], return_tensors="pt", padding=True,
                             truncation=True, max_length=192).to(self.device)
            with self.torch.no_grad():
                ids = self.model.generate(**batch, num_beams=4, max_new_tokens=160,
                                          no_repeat_ngram_size=3)
            outputs += self.tok.batch_decode(ids, skip_special_tokens=True)
        return " ".join(o.strip() for o in outputs)


def load_engine() -> Engine:
    model_dir = os.getenv("MODEL_DIR", "")
    if model_dir and os.path.isdir(model_dir):
        try:
            engine = ModelEngine(model_dir)
            log.info("Loaded model from %s", model_dir)
            return engine
        except Exception as exc:  # missing torch, bad checkpoint, etc.
            log.warning("Model load failed (%s). Using rule engine.", exc)
    else:
        log.info("MODEL_DIR not set. Using rule engine.")
    return RuleEngine()
