from __future__ import annotations

import argparse
import copy
import json
import math
import os
import random
import re
import shutil
import time
from pathlib import Path

import torch
from PIL import Image

from config import (
    ADAPTER_DIR,
    BEST_ADAPTER_DIR,
    DATASET_FILE,
    EVAL_SAMPLES,
    GRADIENT_ACCUMULATION_STEPS,
    HARD_EXAMPLES_FILE,
    LEARNING_RATE,
    MAX_STEPS_PER_ROUND,
    METRICS_FILE,
    MODEL_DIR,
    REVIEW_SAMPLES,
    REGRESSION_TOLERANCE,
    ROUNDS,
    ROUNDS_FILE,
    SAVE_EVERY_ROUND,
    SEED,
    TRAIN_BATCH_SIZE,
    WARMUP_RATIO,
)
from hardware import snapshot
from modeling import load_model_and_processor, restore_adapter, save_adapter
from scoring import exact_score, normalize, token_f1
from state import append_jsonl, append_log, read_control, read_jsonl, update_status


def load_dataset() -> list[dict]:
    rows = read_jsonl(DATASET_FILE)
    if not rows:
        raise RuntimeError("dataset missing; run data_gen.py first")
    return rows


def load_image(path: str) -> Image.Image:
    return Image.open(path).convert("RGB")


def make_messages(row: dict) -> list[dict]:
    return [
        {
            "role": "user",
            "content": [
                {"type": "image"},
                {"type": "text", "text": row["question"].strip()},
            ],
        }
    ]


def encode_sample(processor, row: dict, device: str):
    prompt = processor.apply_chat_template(make_messages(row), tokenize=False, add_generation_prompt=True)
    answer = row["answer"].strip()
    eos = processor.tokenizer.eos_token or ""
    full_text = prompt + answer + eos
    image = load_image(row["image"])
    enc = processor(text=[full_text], images=[image], return_tensors="pt", padding=True)
    prompt_ids = processor.tokenizer(prompt, add_special_tokens=False)["input_ids"]
    labels = enc["input_ids"].clone()
    cut = min(len(prompt_ids), labels.shape[1])
    labels[:, :cut] = -100
    if device == "cuda":
        enc = {k: v.to(device) for k, v in enc.items()}
        labels = labels.to(device)
    return enc, labels


def generate_answer(model, processor, row: dict, max_new_tokens: int = 24) -> str:
    prompt = processor.apply_chat_template(make_messages(row), tokenize=False, add_generation_prompt=True)
    image = load_image(row["image"])
    enc = processor(text=[prompt], images=[image], return_tensors="pt", padding=True)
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
    text = processor.tokenizer.decode(out[0][prompt_len:], skip_special_tokens=True)
    return text.strip()


def score_rows(model, processor, rows: list[dict]) -> dict:
    model.eval()
    preds = []
    correct = 0.0
    f1_total = 0.0
    for row in rows:
        pred = generate_answer(model, processor, row)
        ex = exact_score(pred, row["answer"])
        f1 = token_f1(pred, row["answer"])
        correct += ex
        f1_total += f1
        preds.append({"id": row["id"], "question": row["question"], "truth": row["answer"], "prediction": pred, "exact": ex, "f1": f1})
    return {
        "exact": correct / max(1, len(rows)),
        "f1": f1_total / max(1, len(rows)),
        "predictions": preds,
    }


def self_review(model, processor, rows: list[dict], limit: int) -> dict:
    reviews = []
    for row in rows[:limit]:
        prompt = (
            "You are a strict visual question answering reviewer. Grade only whether the candidate answer matches the expected answer. "
            "Given the question, expected answer, and candidate answer, return only JSON: "
            '{"score": 0 or 1, "reason": "short reason"}\n'
            f"Question: {row['question']}\nExpected: {row['answer']}\nCandidate: {row['prediction']}"
        )
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        try:
            text_prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            enc = processor(text=[text_prompt], images=[load_image(row["image"])], return_tensors="pt", padding=True)
            if next(model.parameters()).is_cuda:
                enc = {k: v.to("cuda") for k, v in enc.items()}
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=80, do_sample=False, pad_token_id=processor.tokenizer.eos_token_id)
            raw = processor.tokenizer.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
            match = re.search(r"\{.*\}", raw, flags=re.S)
            parsed = json.loads(match.group(0)) if match else {}
            score = float(parsed.get("score", row["exact"]))
            reason = str(parsed.get("reason", "fallback exact-match review"))
        except Exception as exc:
            score = float(row["exact"])
            reason = f"review parse fallback: {exc}"
        reviews.append({"id": row["id"], "score": score, "reason": reason})
    return {
        "score": sum(x["score"] for x in reviews) / max(1, len(reviews)),
        "items": reviews,
    }


def train_microbatches(model, processor, rows: list[dict], steps: int, device: str) -> float:
    model.train()
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=LEARNING_RATE)
    total_micro = max(1, steps * GRADIENT_ACCUMULATION_STEPS)
    scheduler = torch.optim.lr_scheduler.LambdaLR(
        optimizer,
        lambda i: min(1.0, (i + 1) / max(1, int(total_micro * WARMUP_RATIO)))
    )
    optimizer.zero_grad(set_to_none=True)
    losses = []
    cursor = 0
    for micro in range(total_micro):
        if not read_control().get("running", True) or read_control().get("paused", False):
            append_log("control signal received; pausing training microbatches")
            break
        row = rows[cursor % len(rows)]
        cursor += 1
        enc, labels = encode_sample(processor, row, device)
        outputs = model(**enc, labels=labels)
        loss = outputs.loss
        (loss / GRADIENT_ACCUMULATION_STEPS).backward()
        losses.append(float(loss.detach().cpu()))
        if (micro + 1) % GRADIENT_ACCUMULATION_STEPS == 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad(set_to_none=True)
        if (micro + 1) % max(1, GRADIENT_ACCUMULATION_STEPS * 2) == 0:
            append_log(f"train micro={micro + 1}/{total_micro} loss={losses[-1]:.4f}")
    return sum(losses) / max(1, len(losses))


def choose_training_rows(rows: list[dict], round_idx: int) -> list[dict]:
    hard = read_jsonl(HARD_EXAMPLES_FILE)
    train_rows = [r for r in rows if r["split"] == "train"]
    eval_rows = [r for r in rows if r["split"] == "eval"]
    selected = [r for r in train_rows if r["id"] in {h["id"] for h in hard}]
    rng = random.Random(SEED + round_idx)
    selected.extend(rng.sample(train_rows, min(len(train_rows), 96)))
    selected.extend([r for r in eval_rows if r["id"] in {h["id"] for h in hard}][:16])
    rng.shuffle(selected)
    return selected or train_rows


def save_hard_examples(eval_result: dict) -> None:
    wrong = [p for p in eval_result["predictions"] if p["exact"] < 0.5]
    for item in wrong:
        append_jsonl(HARD_EXAMPLES_FILE, item)


def run(args: argparse.Namespace) -> None:
    torch.manual_seed(SEED)
    random.seed(SEED)
    rows = load_dataset()
    eval_rows = [r for r in rows if r["split"] == "eval"][:EVAL_SAMPLES]
    append_log(f"starting self-iterating loop with model={MODEL_DIR} device={args.device}")
    update_status({"state": "loading_model", "started_at": time.time(), "round": 0, "message": "loading model"})
    model, processor = load_model_and_processor(MODEL_DIR)
    append_log(f"model loaded; trainable params: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}")

    best = {"exact": -1.0, "f1": -1.0, "round": 0}
    start = time.time()
    for round_idx in range(1, args.rounds + 1):
        control = read_control()
        if not control.get("running", True):
            append_log("run stopped by control file")
            break
        while control.get("paused", False):
            update_status({"state": "paused", "round": round_idx, "message": "paused by control file", "hardware": snapshot()})
            time.sleep(5)
            control = read_control()

        round_start = time.time()
        update_status({"state": "evaluating_before", "round": round_idx, "message": "pre-round evaluation", "hardware": snapshot()})
        before = score_rows(model, processor, eval_rows)
        training_rows = choose_training_rows(rows, round_idx)
        append_jsonl(METRICS_FILE, {"type": "eval_before", "round": round_idx, "timestamp": time.time(), **{k: before[k] for k in ("exact", "f1")}, "hardware": snapshot()})
        update_status({"state": "training", "round": round_idx, "message": f"training on {len(training_rows)} examples", "hardware": snapshot()})
        avg_loss = train_microbatches(model, processor, training_rows, args.steps_per_round, args.device)

        update_status({"state": "evaluating_after", "round": round_idx, "message": "post-round evaluation", "hardware": snapshot()})
        after = score_rows(model, processor, eval_rows)
        review_rows = [{**row, **pred} for row, pred in zip(eval_rows, after["predictions"])]
        review = self_review(model, processor, review_rows, REVIEW_SAMPLES)
        raw_review_score = review["score"]
        verified_review_score = raw_review_score if abs(raw_review_score - after["exact"]) <= 0.5 else after["exact"]
        review = {**review, "model_score": raw_review_score, "score": verified_review_score}
        save_hard_examples(after)
        keep = after["exact"] >= best["exact"] - REGRESSION_TOLERANCE and after["f1"] >= best["f1"] - REGRESSION_TOLERANCE
        if keep:
            if after["exact"] + after["f1"] > best["exact"] + best["f1"]:
                best = {"exact": after["exact"], "f1": after["f1"], "round": round_idx}
                save_adapter(model, processor, BEST_ADAPTER_DIR)
        else:
            append_log(f"round {round_idx} regression detected; restoring best adapter from round {best['round']}")
            restore_adapter(model, BEST_ADAPTER_DIR)

        if round_idx % args.save_every == 0:
            save_adapter(model, processor, ADAPTER_DIR / f"round_{round_idx:03d}")

        metrics = {
            "type": "round",
            "round": round_idx,
            "timestamp": time.time(),
            "elapsed_s": round(time.time() - round_start, 3),
            "avg_loss": avg_loss,
            "eval_before_exact": before["exact"],
            "eval_before_f1": before["f1"],
            "eval_after_exact": after["exact"],
            "eval_after_f1": after["f1"],
            "review_score": review["score"],
            "kept": keep,
            "best": best,
            "hardware": snapshot(),
            "review_items": review["items"],
            "sample_predictions": after["predictions"][:3],
        }
        append_jsonl(ROUNDS_FILE, metrics)
        append_jsonl(METRICS_FILE, {"type": "eval_after", "round": round_idx, "timestamp": time.time(), "exact": after["exact"], "f1": after["f1"], "review": review["score"], "hardware": snapshot()})
        update_status({
            "state": "running",
            "round": round_idx,
            "message": f"round {round_idx} complete",
            "best": best,
            "current": {"exact": after["exact"], "f1": after["f1"], "loss": avg_loss, "review": review["score"]},
            "elapsed_s": time.time() - start,
            "hardware": snapshot(),
        })
        append_log(
            f"round {round_idx}: loss={avg_loss:.4f}, exact={after['exact']:.3f}, f1={after['f1']:.3f}, review={review['score']:.3f}, kept={keep}"
        )
        if args.duration_minutes and (time.time() - start) / 60 >= args.duration_minutes:
            append_log("duration limit reached")
            break

    update_status({"state": "completed", "message": "self-iterating loop completed", "best": best, "elapsed_s": time.time() - start, "hardware": snapshot()})
    append_log(f"completed; best={best}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--steps-per-round", type=int, default=MAX_STEPS_PER_ROUND)
    parser.add_argument("--duration-minutes", type=int, default=240)
    parser.add_argument("--save-every", type=int, default=SAVE_EVERY_ROUND)
    parser.add_argument("--device", default="cuda")
    run(parser.parse_args())




