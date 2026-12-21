"""PEFT: fine-tune a small Arabic BERT model with LoRA to route questions.

MIZAN normally asks Gemini to route each question (labor law, consumer law, both,
small talk, out of scope). This script trains a local alternative with LoRA
(Low-Rank Adaptation, from the `peft` library): the pretrained model stays frozen,
and only small low-rank matrices in the attention layers, plus the new classification
head, are trained: about 1% of the model's weights.

Training data: finetune/router_train.json, questions written by the team.
Test data: the 36 labeled questions in evaluation/test_set*.json (never trained on).

usage (from the project root):
    pip install -r requirements-finetune.txt
    python -m finetune.train_router_lora

Output:
    finetune/router-lora/        the LoRA adapter, its classification head and the tokenizer
    finetune/router_results.json accuracy on the test sets, per-question predictions
"""
import json
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, TaskType, get_peft_model
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
BASE_MODEL = "aubmindlab/bert-base-arabertv02-twitter"   # AraBERT, also pretrained on dialect tweets
LABELS = ["legal_labor", "legal_consumer", "legal_both", "chitchat", "out_of_scope"]
ADAPTER_DIR = ROOT / "finetune" / "router-lora"
RESULTS = ROOT / "finetune" / "router_results.json"

EPOCHS = 12
BATCH = 16
LR = 1e-3
SEED = 42


def label_of(item):
    """Test-set items have route + law; turn them into one router label."""
    if item["route"] != "legal":
        return item["route"]
    return {"labor": "legal_labor", "consumer": "legal_consumer"}.get(item["law"], "legal_both")


def predict(model, tokenizer, questions):
    model.eval()
    with torch.no_grad():
        enc = tokenizer(questions, padding=True, truncation=True, max_length=64, return_tensors="pt")
        return [LABELS[i] for i in model(**enc).logits.argmax(-1).tolist()]


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)

    train = json.loads((ROOT / "finetune" / "router_train.json").read_text(encoding="utf-8"))
    test = []
    for name in ("test_set.json", "test_set_hard.json"):
        test += json.loads((ROOT / "evaluation" / name).read_text(encoding="utf-8"))
    test_questions = {t["question"] for t in test}
    assert not test_questions & {t["question"] for t in train}, "a test question is in the training data"

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL, num_labels=len(LABELS), use_safetensors=True,
        id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)},
    )

    # LoRA: rank-8 updates on the attention query and value matrices.
    # The classification head and the pooler are new (not in the pretrained checkpoint),
    # so they are trained in full and saved with the adapter.
    config = LoraConfig(task_type=TaskType.SEQ_CLS, r=8, lora_alpha=16, lora_dropout=0.1,
                        target_modules=["query", "value"], modules_to_save=["classifier", "pooler"])
    model = get_peft_model(model, config)
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    print(f"trainable parameters: {trainable:,} of {total:,} ({100 * trainable / total:.2f}%)")

    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
    started = time.time()
    for epoch in range(EPOCHS):
        model.train()
        random.shuffle(train)
        total_loss = 0.0
        for i in range(0, len(train), BATCH):
            batch = train[i:i + BATCH]
            enc = tokenizer([b["question"] for b in batch], padding=True, truncation=True,
                            max_length=64, return_tensors="pt")
            labels = torch.tensor([LABELS.index(b["label"]) for b in batch])
            loss = model(**enc, labels=labels).loss
            loss.backward()
            optimizer.step()
            optimizer.zero_grad()
            total_loss += loss.item() * len(batch)
        print(f"epoch {epoch + 1}/{EPOCHS}  loss {total_loss / len(train):.3f}")
    train_seconds = time.time() - started

    model.save_pretrained(ADAPTER_DIR)
    tokenizer.save_pretrained(ADAPTER_DIR)
    (ADAPTER_DIR / "labels.json").write_text(json.dumps(LABELS), encoding="utf-8")
    (ADAPTER_DIR / "README.md").unlink(missing_ok=True)   # auto-generated template, not needed

    started = time.time()
    preds = predict(model, tokenizer, [t["question"] for t in test])
    per_question_ms = 1000 * (time.time() - started) / len(test)
    gold = [label_of(t) for t in test]
    # what the graph does with the label: the route, and the law it searches
    route = lambda label: "legal" if label.startswith("legal") else label
    exact = sum(p == g for p, g in zip(preds, gold))
    route_ok = sum(route(p) == route(g) for p, g in zip(preds, gold))

    results = {
        "base_model": BASE_MODEL,
        "method": "LoRA r=8, alpha=16, on attention query/value; classifier and pooler trained in full",
        "trainable_parameters": trainable,
        "total_parameters": total,
        "train_examples": len(train),
        "epochs": EPOCHS,
        "train_seconds": round(train_seconds, 1),
        "test_questions": len(test),
        "label_accuracy": f"{exact}/{len(test)}",
        "route_accuracy": f"{route_ok}/{len(test)}",
        "ms_per_question_cpu": round(per_question_ms, 1),
        "predictions": [{"question": t["question"], "expected": g, "predicted": p}
                        for t, g, p in zip(test, gold, preds)],
    }
    RESULTS.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"label accuracy {exact}/{len(test)}, route accuracy {route_ok}/{len(test)}")
    for r in results["predictions"]:
        if r["expected"] != r["predicted"]:
            print("  wrong:", r["question"], "| expected", r["expected"], "got", r["predicted"])


if __name__ == "__main__":
    main()
