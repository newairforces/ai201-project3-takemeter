from __future__ import annotations

import os
from functools import lru_cache
from typing import Dict, List

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

DEFAULT_LABELS = ["analysis", "hot_take", "reaction", "news"]


def _device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


@lru_cache(maxsize=2)
def load_artifacts(model_path: str):
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForSequenceClassification.from_pretrained(model_path)
    model.to(_device())
    model.eval()
    return tokenizer, model


def _labels_from_model(model) -> List[str]:
    id2label = getattr(model.config, "id2label", None) or {}
    if id2label:
        ordered = [id2label[int(i)] for i in sorted(id2label, key=lambda x: int(x))]
        if ordered:
            return ordered
    return DEFAULT_LABELS


@torch.inference_mode()
def classify_text(text: str, model_path: str | None = None) -> Dict[str, object]:
    model_path = model_path or os.environ.get("TAKEMETER_MODEL_PATH", "models/takemeter")
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Model path '{model_path}' does not exist. Point --model-path at a trained checkpoint."
        )

    tokenizer, model = load_artifacts(model_path)
    labels = _labels_from_model(model)

    encoded = tokenizer(
        text,
        truncation=True,
        padding=True,
        return_tensors="pt",
    ).to(_device())

    logits = model(**encoded).logits
    probs = torch.softmax(logits, dim=-1).squeeze(0)
    best_idx = int(torch.argmax(probs).item())

    scores = {
        labels[idx]: float(probs[idx].item())
        for idx in range(min(len(labels), probs.shape[-1]))
    }
    return {
        "label": labels[best_idx],
        "confidence": float(probs[best_idx].item()),
        "scores": scores,
    }
