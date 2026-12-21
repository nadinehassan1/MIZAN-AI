"""The LoRA-fine-tuned router (see finetune/train_router_lora.py).

Used only when ROUTER=lora is set (in .env or the app's Secrets), the adapter has been
trained into finetune/router-lora/, and requirements-finetune.txt is installed.
Otherwise MIZAN routes with Gemini as before.
"""
import importlib.util
import json
import os
from functools import lru_cache
from pathlib import Path

ADAPTER_DIR = Path(__file__).resolve().parent.parent / "finetune" / "router-lora"


def enabled():
    """True only if switched on, trained, and the PEFT libraries are installed."""
    return (os.getenv("ROUTER", "").lower() == "lora"
            and (ADAPTER_DIR / "labels.json").exists()
            and importlib.util.find_spec("peft") is not None)


@lru_cache(maxsize=1)
def _load():
    # imported here, so the app does not need torch unless the LoRA router is switched on
    import torch
    from peft import PeftConfig, PeftModel
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    labels = json.loads((ADAPTER_DIR / "labels.json").read_text(encoding="utf-8"))
    base = PeftConfig.from_pretrained(ADAPTER_DIR).base_model_name_or_path
    model = AutoModelForSequenceClassification.from_pretrained(
        base, num_labels=len(labels), use_safetensors=True)
    model = PeftModel.from_pretrained(model, ADAPTER_DIR)   # adds the LoRA weights, classifier and pooler
    model.eval()
    return torch, AutoTokenizer.from_pretrained(ADAPTER_DIR), model, labels


def classify(question):
    """Return (label, confidence) for one question."""
    torch, tokenizer, model, labels = _load()
    with torch.no_grad():
        enc = tokenizer(question, truncation=True, max_length=64, return_tensors="pt")
        probs = model(**enc).logits.softmax(-1)[0]
    i = int(probs.argmax())
    return labels[i], float(probs[i])
