"""Build training data (JSONL: lang, source, target) for en / hi / mr.

English : real complex->simple pairs from a public dataset (default: WikiAuto).
Hindi/Marathi : real parallel simplification data is scarce, so we create
  synthetic pairs by machine-translating the English pairs with NLLB.
  Translated text can sound unnatural, so ALWAYS mix in hand-written pairs
  (--extra) and have a native speaker review a sample.

Usage:
  python training/prepare_data.py --out data/train.jsonl --n_en 20000 --n_translate 6000 \
      --extra data/sample/seed.jsonl
Dataset names/columns change over time; adjust --en_dataset/--src_col/--tgt_col if needed.
"""
import argparse
import json
import random


def load_english(name, config, split, src_col, tgt_col, n):
    from datasets import load_dataset

    ds = load_dataset(name, config, split=split)
    rows = []
    for ex in ds:
        s, t = ex[src_col], ex[tgt_col]
        if s and t and s.strip() != t.strip() and 5 <= len(s.split()) <= 60:
            rows.append({"lang": "en", "source": s.strip(), "target": t.strip()})
        if len(rows) >= n:
            break
    return rows


def translate_pairs(rows, lang, nllb_code, model_name, batch=16):
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(model_name, src_lang="eng_Latn")
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name).to(dev).eval()

    def tr(texts):
        out = []
        for i in range(0, len(texts), batch):
            enc = tok(texts[i:i + batch], return_tensors="pt", padding=True,
                      truncation=True, max_length=160).to(dev)
            with torch.no_grad():
                ids = model.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(nllb_code),
                                     num_beams=4, max_new_tokens=200)
            out += tok.batch_decode(ids, skip_special_tokens=True)
        return out

    src = tr([r["source"] for r in rows])
    tgt = tr([r["target"] for r in rows])
    return [{"lang": lang, "source": s, "target": t} for s, t in zip(src, tgt) if s != t]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/train.jsonl")
    ap.add_argument("--en_dataset", default="chaojiang06/wiki_auto")
    ap.add_argument("--en_config", default="auto")
    ap.add_argument("--en_split", default="part_1")
    ap.add_argument("--src_col", default="normal_sentence")
    ap.add_argument("--tgt_col", default="simple_sentence")
    ap.add_argument("--n_en", type=int, default=20000)
    ap.add_argument("--n_translate", type=int, default=6000)
    ap.add_argument("--nllb", default="facebook/nllb-200-distilled-600M")
    ap.add_argument("--extra", nargs="*", default=[], help="hand-written JSONL files to add")
    ap.add_argument("--extra_weight", type=int, default=5, help="repeat hand-written rows")
    a = ap.parse_args()

    random.seed(42)
    en = load_english(a.en_dataset, a.en_config, a.en_split, a.src_col, a.tgt_col, a.n_en)
    print("English pairs:", len(en))
    seed = random.sample(en, min(a.n_translate, len(en)))
    hi = translate_pairs(seed, "hi", "hin_Deva", a.nllb)
    mr = translate_pairs(seed, "mr", "mar_Deva", a.nllb)
    print("Synthetic Hindi:", len(hi), "Marathi:", len(mr))

    extra = []
    for path in a.extra:
        with open(path, encoding="utf-8") as f:
            extra += [json.loads(l) for l in f if l.strip()]
    rows = en + hi + mr + extra * a.extra_weight
    random.shuffle(rows)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("Wrote", len(rows), "rows to", a.out)


if __name__ == "__main__":
    main()
