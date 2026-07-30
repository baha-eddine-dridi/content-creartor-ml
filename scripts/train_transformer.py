from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_jsonl(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            rows.append({"input": str(row["input"]), "output": str(row["output"])})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune FLAN-T5-small for Opus Lab lesson JSON generation.")
    parser.add_argument("--dataset", default="data/transformer_train_1k.jsonl")
    parser.add_argument("--output-dir", default="models/transformer-content-generator")
    parser.add_argument("--base-model", default="google/flan-t5-small")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--max-input-length", type=int, default=512)
    parser.add_argument("--max-output-length", type=int, default=768)
    parser.add_argument("--learning-rate", type=float, default=5e-5)
    parser.add_argument("--limit", type=int, default=0, help="Optional limit for quick smoke training. 0 means all rows.")
    args = parser.parse_args()

    try:
        import torch
        from torch.utils.data import Dataset
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, DataCollatorForSeq2Seq, Trainer, TrainingArguments
    except Exception as err:
        raise SystemExit(
            "Missing transformer dependencies. Install with: pip install torch transformers datasets accelerate sentencepiece"
        ) from err

    rows = load_jsonl(Path(args.dataset))
    if args.limit > 0:
        rows = rows[: args.limit]
    if not rows:
        raise SystemExit("Dataset is empty")

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForSeq2SeqLM.from_pretrained(args.base_model)

    class LessonDataset(Dataset):
        def __init__(self, examples: list[dict[str, str]]):
            self.examples = examples

        def __len__(self) -> int:
            return len(self.examples)

        def __getitem__(self, index: int) -> dict[str, Any]:
            row = self.examples[index]
            model_inputs = tokenizer(row["input"], max_length=args.max_input_length, truncation=True)
            labels = tokenizer(text_target=row["output"], max_length=args.max_output_length, truncation=True)
            model_inputs["labels"] = labels["input_ids"]
            return model_inputs

    split_at = max(1, int(len(rows) * 0.95))
    train_rows = rows[:split_at]
    eval_rows = rows[split_at:] or rows[:1]
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    training_args = TrainingArguments(
        output_dir=str(output_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        logging_steps=25,
        save_strategy="epoch",
        eval_strategy="epoch",
        report_to=[],
        fp16=torch.cuda.is_available(),
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=LessonDataset(train_rows),
        eval_dataset=LessonDataset(eval_rows),
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, model=model),
    )
    trainer.train()
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    print(f"Transformer model saved to {output_dir}")


if __name__ == "__main__":
    main()
