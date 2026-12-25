from __future__ import annotations

import re
from difflib import SequenceMatcher

ALIASES = {
    "direct hit": {"target", "bullseye", "target hit"},
    "electric torch": {"flashlight", "torch", "flash light"},
    "camera with flash": {"camera", "camera flash", "flash camera"},
    "smiling face with heart-shaped eyes": {"heart eyes", "heart eyes face", "heart-shaped eyes", "smiling heart eyes"},
    "smiling face with open mouth": {"smiling face", "open mouth smiling face"},
    "grinning face": {"grinning", "grinning face"},
    "heart decoration": {"heart", "red heart"},
    "pile of poo": {"poop", "poo"},
}


def normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def exact_score(prediction: str, truth: str) -> float:
    return 1.0 if normalize(prediction) == normalize(truth) else 0.0


def token_f1(prediction: str, truth: str) -> float:
    pred = normalize(prediction).split()
    gold = normalize(truth).split()
    if not pred or not gold:
        return 1.0 if pred == gold else 0.0
    common = {}
    for tok in pred:
        common[tok] = common.get(tok, 0) + 1
    overlap = 0
    for tok in gold:
        if common.get(tok, 0) > 0:
            overlap += 1
            common[tok] -= 1
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred)
    recall = overlap / len(gold)
    return 2 * precision * recall / (precision + recall)


def semantic_score(prediction: str, truth: str, task_type: str | None = None) -> float:
    pred = normalize(prediction)
    gold = normalize(truth)
    if pred == gold:
        return 1.0
    aliases = ALIASES.get(gold, set())
    if pred in {normalize(x) for x in aliases}:
        return 1.0
    if task_type and task_type.startswith("emoji_"):
        if SequenceMatcher(None, pred, gold).ratio() >= 0.62:
            return 1.0
        if token_f1(pred, gold) >= 0.5:
            return 1.0
    return 0.0


def answer_score(prediction: str, row: dict) -> float:
    return exact_score(prediction, row.get("answer", ""))


def answer_f1(prediction: str, row: dict) -> float:
    return token_f1(prediction, row.get("answer", ""))
