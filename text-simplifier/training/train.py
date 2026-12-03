"""Fine-tune mT5 for trilingual text simplification.

  python training/train.py --data data/train.jsonl --out models/simplifier-mt5

Notes
- mT5 is unstable in fp16. Use --bf16 on Ampere+ GPUs, or leave both off.
- Input format: "simplify <language>: <complex sentence>"  -> simple sentence.
"""
import argparse

from datasets import load_dataset
from transformers import (AutoModelForSeq2SeqLM, AutoTokenizer, DataCollatorForSeq2Seq,
                          Seq2SeqTrainer, Seq2SeqTrainingArguments)

NAME = {"en": "english", "hi": "hindi", "mr": "marathi"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/train.jsonl")
    ap.add_argument("--out", default="models/simplifier-mt5")
    ap.add_argument("--base", default="google/mt5-small")
    ap.add_argument("--epochs", type=float, default=5)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--max_len", type=int, default=192)
    ap.add_argument("--bf16", action="store_true")
    a = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(a.base)
    model = AutoModelForSeq2SeqLM.from_pretrained(a.base)

    ds = load_dataset("json", data_files=a.data, split="train").train_test_split(0.05, seed=42)

    def prep(batch):
        src = [f"simplify {NAME[l]}: {s}" for l, s in zip(batch["lang"], batch["source"])]
        enc = tok(src, max_length=a.max_len, truncation=True)
        enc["labels"] = tok(text_target=batch["target"], max_length=a.max_len, truncation=True)["input_ids"]
        return enc

    ds = ds.map(prep, batched=True, remove_columns=ds["train"].column_names)

    args = Seq2SeqTrainingArguments(
        output_dir=a.out, num_train_epochs=a.epochs, learning_rate=a.lr,
        per_device_train_batch_size=a.batch, per_device_eval_batch_size=a.batch,
        eval_strategy="epoch", save_strategy="epoch", save_total_limit=2,
        load_best_model_at_end=True, metric_for_best_model="eval_loss",
        weight_decay=0.01, warmup_ratio=0.05, logging_steps=50,
        bf16=a.bf16, report_to="none",
    )
    trainer = Seq2SeqTrainer(model=model, args=args, train_dataset=ds["train"],
                             eval_dataset=ds["test"], processing_class=tok,
                             data_collator=DataCollatorForSeq2Seq(tok, model=model))
    trainer.train()
    trainer.save_model(a.out)
    tok.save_pretrained(a.out)
    print("Saved to", a.out)


if __name__ == "__main__":
    main()
