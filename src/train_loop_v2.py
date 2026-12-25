from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import torch
from PIL import Image, ImageFilter

from config import (
    ADAPTER_V2_DIR,
    BEST_ADAPTER_V2_DIR,
    DATASET_V2_FILE,
    EVAL_CONSENSUS_SAMPLES,
    EVAL_INTERVENTION_SAMPLES,
    EVAL_SAMPLES,
    GRADIENT_ACCUMULATION_STEPS,
    HARD_V2_FILE,
    LEARNING_RATE_A,
    LEARNING_RATE_B,
    MAX_STEPS_PER_ROUND,
    METRICS_V2_FILE,
    MODEL_DIR,
    REGRESSION_TOLERANCE,
    ROUNDS,
    ROUNDS_V2_FILE,
    SAVE_EVERY_ROUND,
    SEED,
    STATUS_V2_FILE,
    WARMUP_RATIO,
)
from eval_v2 import evaluate_v2
from lessons import load_action_weights, summarize_round
from hardware import snapshot
from scoring import normalize
from modeling import load_model_and_processor, restore_adapter, save_adapter
from state import append_jsonl, append_log, read_control, read_jsonl, write_json


def load_dataset() -> list[dict]:
    rows = read_jsonl(DATASET_V2_FILE)
    if not rows:
        raise RuntimeError("dataset_v2 missing; run data_gen_v2.py first")
    return rows


def encode_visual(processor, row: dict, device: str):
    from PIL import Image

    prompt = processor.apply_chat_template(
        [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": row["question"].strip()}]}],
        tokenize=False,
        add_generation_prompt=True,
    )
    full_text = prompt + row["answer"].strip() + (processor.tokenizer.eos_token or "")
    image = Image.open(row["image"]).convert("RGB")
    if row.get("intervention") == "blur":
        image = image.filter(ImageFilter.GaussianBlur(radius=10))
    enc = processor(text=[full_text], images=[image], return_tensors="pt", padding=True)
    labels = enc["input_ids"].clone()
    prompt_len = len(processor.tokenizer(prompt, add_special_tokens=False)["input_ids"])
    labels[:, : min(prompt_len, labels.shape[1])] = -100
    if device == "cuda":
        enc = {k: v.to(device) for k, v in enc.items()}
        labels = labels.to(device)
    return enc, labels


def build_optimizer(model):
    a_params = [p for n, p in model.named_parameters() if p.requires_grad and "lora_A" in n]
    b_params = [p for n, p in model.named_parameters() if p.requires_grad and "lora_B" in n]
    other = [p for n, p in model.named_parameters() if p.requires_grad and "lora_A" not in n and "lora_B" not in n]
    groups = []
    if a_params:
        groups.append({"params": a_params, "lr": LEARNING_RATE_A})
    if b_params:
        groups.append({"params": b_params, "lr": LEARNING_RATE_B})
    if other:
        groups.append({"params": other, "lr": (LEARNING_RATE_A + LEARNING_RATE_B) / 2})
    return torch.optim.AdamW(groups)


def select_training_rows(rows: list[dict], round_idx: int) -> list[dict]:
    train_rows = [r for r in rows if r.get("split") == "train"]
    hard_rows = read_jsonl(HARD_V2_FILE)
    hard_tasks = {r.get("task_type") for r in hard_rows if r.get("task_type")}
    hard_reasons = {r.get("reason") for r in hard_rows}
    action_weights = load_action_weights()
    weighted = []
    for row in train_rows:
        weight = 1.0 + 0.25 * int(row.get("difficulty", 1))
        if row.get("task_type") in hard_tasks:
            weight += 1.75
        if row.get("source") == "twemoji":
            weight += 0.35
        if action_weights.get("visual_intervention", 0) > 0 and row.get("source") == "rulezero_synthetic":
            weight += action_weights["visual_intervention"]
        weighted.extend([row] * max(1, int(weight * 2)))
    rng = random.Random(SEED + round_idx)
    selected = rng.sample(weighted, min(140, len(weighted))) if weighted else train_rows
    if "visual_intervention_stable" in hard_reasons:
        controls = []
        for row in selected:
            if row.get("task_type") in hard_tasks and rng.random() < 0.22:
                controls.append({
                    **row,
                    "id": f"{row.get('id')}_blur_control",
                    "answer": "unknown",
                    "intervention": "blur",
                    "question": row.get("question", "") + " If the visual evidence is blurred or unavailable, answer unknown.",
                })
        selected.extend(controls)
    return selected

def train_microbatches(model, processor, rows: list[dict], steps: int, device: str) -> float:
    model.train()
    optimizer = build_optimizer(model)
    total_micro = max(1, steps * GRADIENT_ACCUMULATION_STEPS)
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda i: min(1.0, (i + 1) / max(1, int(total_micro * WARMUP_RATIO))))
    optimizer.zero_grad(set_to_none=True)
    losses = []
    cursor = 0
    for micro in range(total_micro):
        control = read_control()
        if not control.get("running", True) or control.get("paused", False):
            append_log("v2 control signal received; pausing microbatches")
            break
        row = rows[cursor % len(rows)]
        cursor += 1
        enc, labels = encode_visual(processor, row, device)
        outputs = model(**enc, labels=labels)
        loss = outputs.loss
        (loss / GRADIENT_ACCUMULATION_STEPS).backward()
        losses.append(float(loss.detach().cpu()))
        if (micro + 1) % GRADIENT_ACCUMULATION_STEPS == 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad(set_to_none=True)
        if (micro + 1) % max(1, GRADIENT_ACCUMULATION_STEPS * 4) == 0:
            append_log(f"v2 train micro={micro + 1}/{total_micro} loss={losses[-1]:.4f}")
    return sum(losses) / max(1, len(losses))


def compact_metrics(metrics: dict) -> dict:
    return {k: v for k, v in metrics.items() if k not in {"visual_predictions", "text_predictions", "blurred_predictions", "consensus_items"}}


def save_hard_examples(metrics: dict) -> None:
    blurred = {p.get("id"): p.get("prediction", "") for p in metrics.get("blurred_predictions", [])}
    for pred in metrics.get("visual_predictions", []):
        stable_under_blur = pred.get("id") in blurred and normalize(pred.get("prediction", "")) == normalize(blurred[pred.get("id")])
        if pred.get("exact", 0.0) < 0.5 or stable_under_blur:
            append_jsonl(HARD_V2_FILE, {**pred, "reason": "wrong" if pred.get("exact", 0.0) < 0.5 else "visual_intervention_stable"})


def run(args: argparse.Namespace) -> None:
    torch.manual_seed(SEED)
    random.seed(SEED)
    rows = load_dataset()
    train_rows = [r for r in rows if r.get("split") == "train"]
    val_rows = [r for r in rows if r.get("split") == "val"]
    test_rows = [r for r in rows if r.get("split") == "test"]
    eval_rows = val_rows[:EVAL_SAMPLES] or val_rows
    consensus_rows = eval_rows[:EVAL_CONSENSUS_SAMPLES]
    intervention_rows = eval_rows[:EVAL_INTERVENTION_SAMPLES]
    append_log(f"starting v2 research-informed loop with {len(train_rows)} train / {len(val_rows)} val / {len(test_rows)} test rows")
    write_json(STATUS_V2_FILE, {"state": "loading_model", "round": 0, "message": "loading model", "hardware": snapshot()})
    model, processor = load_model_and_processor(MODEL_DIR)
    append_log(f"v2 model loaded; trainable params: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}")

    best = {"quality": -1.0, "round": 0}
    start = time.time()
    for round_idx in range(1, args.rounds + 1):
        control = read_control()
        if not control.get("running", True):
            append_log("v2 run stopped by control file")
            break
        while control.get("paused", False):
            write_json(STATUS_V2_FILE, {"state": "paused", "round": round_idx, "message": "paused by control file", "best": best, "hardware": snapshot()})
            time.sleep(5)
            control = read_control()

        round_start = time.time()
        write_json(STATUS_V2_FILE, {"state": "evaluating_before", "round": round_idx, "message": "pre-round evaluation", "best": best, "hardware": snapshot()})
        before = evaluate_v2(model, processor, eval_rows, consensus_rows=consensus_rows, intervention_rows=intervention_rows)
        training_rows = select_training_rows(rows, round_idx)
        append_jsonl(METRICS_V2_FILE, {"type": "eval_before", "round": round_idx, "timestamp": time.time(), **compact_metrics(before), "hardware": snapshot()})
        write_json(STATUS_V2_FILE, {"state": "training", "round": round_idx, "message": f"training on {len(training_rows)} weighted examples", "best": best, "hardware": snapshot()})
        avg_loss = train_microbatches(model, processor, training_rows, args.steps_per_round, args.device)

        write_json(STATUS_V2_FILE, {"state": "evaluating_after", "round": round_idx, "message": "post-round evaluation", "best": best, "hardware": snapshot()})
        after = evaluate_v2(model, processor, eval_rows, consensus_rows=consensus_rows, intervention_rows=intervention_rows)
        save_hard_examples(after)
        quality = after["quality"]
        keep = quality >= best["quality"] - REGRESSION_TOLERANCE
        if keep and quality > best["quality"]:
            best = {"quality": quality, "round": round_idx, **compact_metrics(after)}
            save_adapter(model, processor, BEST_ADAPTER_V2_DIR)
        elif not keep:
            append_log(f"v2 round {round_idx} regression detected; restoring best adapter from round {best['round']}")
            restore_adapter(model, BEST_ADAPTER_V2_DIR)

        if round_idx % args.save_every == 0:
            save_adapter(model, processor, ADAPTER_V2_DIR / f"round_{round_idx:03d}")

        record = {
            "type": "round_v2",
            "round": round_idx,
            "timestamp": time.time(),
            "elapsed_s": round(time.time() - round_start, 3),
            "avg_loss": avg_loss,
            **{f"before_{k}": v for k, v in compact_metrics(before).items()},
            **{f"after_{k}": v for k, v in compact_metrics(after).items()},
            "kept": keep,
            "best": best,
            "hardware": snapshot(),
            "sample_predictions": after.get("visual_predictions", [])[:3],
        }
        append_jsonl(ROUNDS_V2_FILE, record)
        summarize_round(record, previous=locals().get("previous_round"))
        previous_round = record
        append_jsonl(METRICS_V2_FILE, {"type": "eval_after", "round": round_idx, "timestamp": time.time(), **compact_metrics(after), "hardware": snapshot()})
        write_json(STATUS_V2_FILE, {
            "state": "running",
            "round": round_idx,
            "message": f"v2 round {round_idx} complete",
            "best": best,
            "current": compact_metrics(after),
            "loss": avg_loss,
            "elapsed_s": time.time() - start,
            "hardware": snapshot(),
        })
        append_log(
            f"v2 round {round_idx}: loss={avg_loss:.4f}, visual={after['visual_exact']:.3f}, quality={quality:.3f}, "
            f"grounding={after['visual_dependence']:.3f}, hallucination_fp={after['hallucination_fp']:.3f}, kept={keep}"
        )
        if args.duration_minutes and (time.time() - start) / 60 >= args.duration_minutes:
            append_log("v2 duration limit reached")
            break

    if test_rows:
        final = evaluate_v2(model, processor, test_rows, consensus_rows=test_rows[:EVAL_CONSENSUS_SAMPLES], intervention_rows=test_rows[:EVAL_INTERVENTION_SAMPLES])
        write_json(Path("runs") / "final_test_v2.json", compact_metrics(final))
        append_log(f"v2 final test: {compact_metrics(final)}")
    write_json(STATUS_V2_FILE, {"state": "completed", "message": "v2 self-iterating loop completed", "best": best, "elapsed_s": time.time() - start, "hardware": snapshot()})
    append_log(f"v2 completed; best={best}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--steps-per-round", type=int, default=MAX_STEPS_PER_ROUND)
    parser.add_argument("--duration-minutes", type=int, default=240)
    parser.add_argument("--save-every", type=int, default=SAVE_EVERY_ROUND)
    parser.add_argument("--device", default="cuda")
    run(parser.parse_args())
