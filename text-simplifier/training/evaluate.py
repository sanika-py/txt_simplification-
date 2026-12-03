"""Evaluate a trained model per language with SARI and BLEU.

  python training/evaluate.py --model models/simplifier-mt5 --data data/test.jsonl
Needs references; a JSONL with lang/source/target is enough (one reference each).
SARI is built for simplification: it rewards good additions, keeps and deletions.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import evaluate

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.simplifier import ModelEngine, RuleEngine  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="")
    ap.add_argument("--data", required=True)
    a = ap.parse_args()

    engine = ModelEngine(a.model) if a.model else RuleEngine()
    groups = defaultdict(list)
    with open(a.data, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                groups[r["lang"]].append(r)

    sari, bleu = evaluate.load("sari"), evaluate.load("sacrebleu")
    for lang, rows in groups.items():
        src = [r["source"] for r in rows]
        refs = [[r["target"]] for r in rows]
        preds = [engine.simplify(s, lang) for s in src]
        s = sari.compute(sources=src, predictions=preds, references=refs)["sari"]
        b = bleu.compute(predictions=preds, references=refs)["score"]
        print(f"{lang}: SARI={s:.1f}  BLEU={b:.1f}  (n={len(rows)}, engine={engine.name})")


if __name__ == "__main__":
    main()
