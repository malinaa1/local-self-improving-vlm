from __future__ import annotations

import re
from collections import Counter

import torch
from PIL import Image, ImageFilter, ImageOps

from scoring import answer_f1, answer_score, normalize, semantic_score


def visual_messages(row: dict) -> list[dict]:
    return [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": row["question"].strip()}]}]


def text_messages(row: dict) -> list[dict]:
    question = row.get("text_question") or row["question"]
    return [{"role": "user", "content": [{"type": "text", "text": question.strip()}]}]


def load_image(path: str, intervention: str | None = None) -> Image.Image:
    image = Image.open(path).convert("RGB")
    if intervention == "blur":
        return image.filter(ImageFilter.GaussianBlur(radius=10))
    if intervention == "gray":
        return ImageOps.grayscale(image).convert("RGB")
    if intervention == "blank":
        return Image.new("RGB", image.size, (128, 128, 128))
    return image


def _encode(processor, row: dict, mode: str, intervention: str | None = None):
    if mode == "text":
        prompt = processor.apply_chat_template(text_messages(row), tokenize=False, add_generation_prompt=True)
        return processor(text=[prompt], return_tensors="pt", padding=True), prompt
    prompt = processor.apply_chat_template(visual_messages(row), tokenize=False, add_generation_prompt=True)
    image = load_image(row["image"], intervention=intervention)
    return processor(text=[prompt], images=[image], return_tensors="pt", padding=True), prompt


def generate_answer(model, processor, row: dict, mode: str = "visual", intervention: str | None = None, max_new_tokens: int = 24) -> str:
    enc, _ = _encode(processor, row, mode, intervention)
    if next(model.parameters()).is_cuda:
        enc = {k: v.to("cuda") for k, v in enc.items()}
    with torch.no_grad():
        out = model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=processor.tokenizer.eos_token_id,
        )
    prompt_len = enc["input_ids"].shape[1]
    return processor.tokenizer.decode(out[0][prompt_len:], skip_special_tokens=True).strip()


def _aggregate(rows: list[dict], predictions: list[str]) -> dict:
    scored = []
    for row, pred in zip(rows, predictions):
        scored.append({
            "id": row.get("id"),
            "source": row.get("source"),
            "task_type": row.get("task_type"),
            "capability": row.get("capability"),
            "rule_id": row.get("rule_id"),
            "question": row.get("question"),
            "truth": row.get("answer"),
            "prediction": pred,
            "exact": answer_score(pred, row),
            "semantic_exact": semantic_score(pred, row.get("answer", ""), row.get("task_type")),
            "f1": answer_f1(pred, row),
        })
    return {
        "exact": sum(x["exact"] for x in scored) / max(1, len(scored)),
        "semantic_exact": sum(x["semantic_exact"] for x in scored) / max(1, len(scored)),
        "f1": sum(x["f1"] for x in scored) / max(1, len(scored)),
        "predictions": scored,
    }


def evaluate(model, processor, rows: list[dict], mode: str = "visual", intervention: str | None = None) -> dict:
    model.eval()
    preds = [generate_answer(model, processor, row, mode=mode, intervention=intervention) for row in rows]
    return _aggregate(rows, preds)


def consensus_support(model, processor, rows: list[dict], k: int = 3) -> dict:
    if k <= 1:
        return {"support": 1.0, "items": []}
    model.eval()
    items = []
    for row in rows:
        with torch.no_grad():
            enc, _ = _encode(processor, row, "visual")
            if next(model.parameters()).is_cuda:
                enc = {kk: v.to("cuda") for kk, v in enc.items()}
            outs = model.generate(
                **enc,
                max_new_tokens=24,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                num_return_sequences=k,
                pad_token_id=processor.tokenizer.eos_token_id,
            )
        prompt_len = enc["input_ids"].shape[1]
        answers = [processor.tokenizer.decode(out[prompt_len:], skip_special_tokens=True).strip() for out in outs]
        groups = Counter(normalize(a) for a in answers)
        support = max(groups.values()) / k
        items.append({"id": row.get("id"), "answers": answers, "support": support, "groups": dict(groups)})
    return {"support": sum(x["support"] for x in items) / max(1, len(items)), "items": items}


def evaluate_v2(model, processor, rows: list[dict], consensus_rows: list[dict] | None = None, intervention_rows: list[dict] | None = None) -> dict:
    visual = evaluate(model, processor, rows, mode="visual")
    text_rows = [r for r in rows if r.get("text_question")]
    text = evaluate(model, processor, text_rows, mode="text") if text_rows else {"exact": visual["exact"], "f1": visual["f1"], "predictions": []}

    intervention_rows = intervention_rows or rows[: min(12, len(rows))]
    blurred = evaluate(model, processor, intervention_rows, mode="visual", intervention="blur")
    original_by_id = {p["id"]: p for p in visual["predictions"]}
    drift = []
    for p in blurred["predictions"]:
        orig = original_by_id.get(p["id"])
        if orig:
            drift.append(1.0 if normalize(orig["prediction"]) == normalize(p["prediction"]) else 0.0)
    visual_dependence = 1.0 - (sum(drift) / max(1, len(drift)))

    hallucination_rows = [r for r in rows if normalize(str(r.get("answer", ""))) in {"no", "0"}]
    hallucination_fp = 0.0
    if hallucination_rows:
        false_positive = 0
        for row in hallucination_rows:
            pred = generate_answer(model, processor, row, mode="visual")
            if normalize(pred) in {"yes", "true"}:
                false_positive += 1
        hallucination_fp = false_positive / len(hallucination_rows)

    consensus_rows = consensus_rows or rows[: min(6, len(rows))]
    consensus = consensus_support(model, processor, consensus_rows, k=3)

    capability_metrics = {}
    for cap in sorted({p.get("capability") or "unknown" for p in visual["predictions"]}):
        subset = [p for p in visual["predictions"] if (p.get("capability") or "unknown") == cap]
        text_subset = [p for p in text["predictions"] if (p.get("capability") or "unknown") == cap]
        cap_blur = [p for p in blurred["predictions"] if (p.get("capability") or "unknown") == cap]
        orig_by_id = {p["id"]: p for p in subset}
        stable = [1.0 for p in cap_blur if p["id"] in orig_by_id and normalize(orig_by_id[p["id"]]["prediction"]) == normalize(p["prediction"])]
        capability_metrics[cap] = {
            "count": len(subset),
            "visual_exact": sum(p["exact"] for p in subset) / max(1, len(subset)),
            "visual_semantic": sum(p.get("semantic_exact", p["exact"]) for p in subset) / max(1, len(subset)),
            "visual_f1": sum(p["f1"] for p in subset) / max(1, len(subset)),
            "text_exact": sum(p["exact"] for p in text_subset) / max(1, len(text_subset)),
            "visual_dependence": 1.0 - (sum(stable) / max(1, len(cap_blur))),
        }

    metrics = {
        **{f"visual_{k}": v for k, v in visual.items() if k != "predictions"},
        **{f"text_{k}": v for k, v in text.items() if k != "predictions"},
        "visual_semantic": visual.get("semantic_exact", visual["exact"]),
        "text_semantic": text.get("semantic_exact", text["exact"]),
        "text_visual_gap": text["exact"] - visual["exact"],
        "visual_dependence": visual_dependence,
        "evidence_drift": 1.0 - visual_dependence,
        "hallucination_fp": hallucination_fp,
        "consensus_support": consensus["support"],
        "capability_metrics": capability_metrics,
        "quality": 0.50 * visual.get("semantic_exact", visual["exact"]) + 0.10 * visual["exact"] + 0.15 * visual["f1"] + 0.10 * visual_dependence + 0.15 * (1.0 - hallucination_fp),
        "visual_predictions": visual["predictions"],
        "text_predictions": text["predictions"],
        "blurred_predictions": blurred["predictions"],
        "consensus_items": consensus["items"],
    }
    return metrics

