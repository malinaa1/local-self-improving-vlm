from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections import defaultdict
import random
import time
from pathlib import Path

import torch
from PIL import Image, ImageFilter

from config import (
    ADAPTER_V3_DIR,
    BEST_ADAPTER_V3_DIR,
    DATASET_V3_FILE,
    EVAL_CONSENSUS_SAMPLES,
    EVAL_INTERVENTION_SAMPLES,
    FINAL_TEST_V3_FILE,
    EVAL_SAMPLES,
    GRADIENT_ACCUMULATION_STEPS,
    HARD_V3_FILE,
    LEARNING_RATE_A,
    LEARNING_RATE_B,
    MAX_STEPS_PER_ROUND,
    METRICS_V3_FILE,
    MODEL_V3_DIR,
    REGRESSION_TOLERANCE,
    ROUNDS,
    ROUNDS_V3_FILE,
    SAVE_EVERY_ROUND,
    SEED,
    STATUS_V3_FILE,
    WARMUP_RATIO,
)
from eval_v2 import evaluate_v2
from lessons_v3 import load_action_weights, summarize_round
from hardware import snapshot
from scoring import normalize
from modeling_v3 import load_model_and_processor, restore_adapter, save_adapter
from state import append_jsonl, append_log, read_control, read_jsonl, read_json, write_json

GUARD_PROBES_FILE = Path(os.getenv("GUARD_PROBES_FILE", ""))
GUARD_TOLERANCE = float(os.getenv("GUARD_TOLERANCE", "0.05"))
GUARD_FAST_N = int(os.getenv("GUARD_FAST_N", "3"))


def load_dataset() -> list[dict]:
    rows = read_jsonl(DATASET_V3_FILE)
    if not rows:
        raise RuntimeError("dataset_v3 missing; run data_gen_v3.py first")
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


def balanced_eval_rows(rows: list[dict], limit: int) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[row.get("capability") or "unknown"].append(row)
    if not groups:
        return rows[:limit]
    per = max(1, limit // len(groups))
    out = []
    for cap in sorted(groups):
        out.extend(groups[cap][:per])
    i = 0
    while len(out) < min(limit, len(rows)):
        cap = sorted(groups)[i % len(groups)]
        candidates = groups[cap][per:]
        idx = (i // len(groups)) % max(1, len(candidates))
        if candidates:
            out.append(candidates[idx])
        i += 1
    return out[:limit]


def select_training_rows(rows: list[dict], round_idx: int) -> list[dict]:
    train_rows = [r for r in rows if r.get("split") == "train"]
    hard_rows = read_jsonl(HARD_V3_FILE)
    hard_tasks = {r.get("task_type") for r in hard_rows if r.get("task_type")}
    hard_reasons = {r.get("reason") for r in hard_rows}
    action_weights = load_action_weights()
    weak_caps = action_weights.get("capability", {})
    intervention_caps = action_weights.get("visual_intervention", {})
    weighted = []
    for row in train_rows:
        weight = 1.0 + 0.25 * int(row.get("difficulty", 1))
        if row.get("task_type") in hard_tasks:
            weight += 1.75
        if row.get("source") == "twemoji":
            weight += 0.35
        if str(row.get("answer", "")).lower() in {"no", "0", "unknown"}:
            weight += 1.25
        weight += weak_caps.get(row.get("capability"), 0.0)
        if row.get("capability") in intervention_caps and row.get("source") in {"rulezero_synthetic", "capability_benchmark"}:
            weight += intervention_caps[row.get("capability")]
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
            append_log("v3 control signal received; pausing microbatches")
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
            append_log(f"v3 train micro={micro + 1}/{total_micro} loss={losses[-1]:.4f}")
    return sum(losses) / max(1, len(losses))


def compact_metrics(metrics: dict) -> dict:
    return {k: v for k, v in metrics.items() if k not in {"visual_predictions", "text_predictions", "blurred_predictions", "consensus_items"}}


def save_hard_examples(metrics: dict) -> None:
    blurred = {p.get("id"): p.get("prediction", "") for p in metrics.get("blurred_predictions", [])}
    for pred in metrics.get("visual_predictions", []):
        stable_under_blur = pred.get("id") in blurred and normalize(pred.get("prediction", "")) == normalize(blurred[pred.get("id")])
        sem = pred.get("semantic_exact", pred.get("exact", 0.0))
        if sem < 0.5 or stable_under_blur:
            append_jsonl(HARD_V3_FILE, {**pred, "reason": "wrong" if sem < 0.5 else "visual_intervention_stable"})


def run(args: argparse.Namespace) -> None:
    torch.manual_seed(SEED)
    random.seed(SEED)
    rows = load_dataset()
    train_rows = [r for r in rows if r.get("split") == "train"]
    val_rows = [r for r in rows if r.get("split") == "val"]
    test_rows = [r for r in rows if r.get("split") == "test"]
    eval_rows = balanced_eval_rows(val_rows, EVAL_SAMPLES) or val_rows
    consensus_rows = eval_rows[:EVAL_CONSENSUS_SAMPLES]
    intervention_rows = eval_rows[:EVAL_INTERVENTION_SAMPLES]
    previous_rounds = read_jsonl(ROUNDS_V3_FILE)
    previous_status = read_json(STATUS_V3_FILE) if STATUS_V3_FILE.exists() else {}
    dataset_fingerprint = hashlib.sha256(DATASET_V3_FILE.read_bytes()).hexdigest()
    same_metric_scope = previous_status.get("dataset_fingerprint") == dataset_fingerprint
    resume_adapter = Path(args.resume_adapter) if args.resume_adapter else None
    if resume_adapter is None and (previous_rounds or previous_status.get("state") in {"stopped_by_user", "completed"}):
        candidate = BEST_ADAPTER_V3_DIR
        if candidate.exists():
            resume_adapter = candidate
    best = (previous_status.get("best") if same_metric_scope else None) or {"quality": -1.0, "round": 0, "dataset_fingerprint": dataset_fingerprint}
    best["dataset_fingerprint"] = dataset_fingerprint
    start_round = max([int(r.get("round", 0)) for r in previous_rounds] or [0]) + 1 if resume_adapter else 1
    append_log(f"starting v3 capability-expanded loop with {len(train_rows)} train / {len(val_rows)} val / {len(test_rows)} test rows")
    write_json(STATUS_V3_FILE, {"state": "loading_model", "round": start_round - 1, "message": "loading model", "best": best, "hardware": snapshot()})
    model, processor = load_model_and_processor(MODEL_V3_DIR, adapter_dir=resume_adapter)
    append_log(f"v3 model loaded; trainable params: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}; resume_adapter={resume_adapter or 'fresh'}")
    fast_guard = None
    best_guard = {"total": -1.0, "round": 0}
    if GUARD_PROBES_FILE and GUARD_PROBES_FILE.exists():
        from guard_gate import FastGuard

        fast_guard = FastGuard(GUARD_PROBES_FILE, GUARD_FAST_N)
        append_log(f"guard gating enabled with {GUARD_FAST_N} probes per dimension")
        anchor = fast_guard.score(model, processor)["total"]
        best_guard = {"total": anchor, "round": 0, "note": "base anchor"}
        append_log(f"guard base anchor on fast probes={anchor:.3f}")

    start = time.time()
    for round_idx in range(start_round, start_round + args.rounds):
        control = read_control()
        if not control.get("running", True):
            append_log("v2 run stopped by control file")
            break
        while control.get("paused", False):
            write_json(STATUS_V3_FILE, {"state": "paused", "round": round_idx, "message": "paused by control file", "best": best, "hardware": snapshot()})
            time.sleep(5)
            control = read_control()

        round_start = time.time()
        write_json(STATUS_V3_FILE, {"state": "evaluating_before", "round": round_idx, "message": "pre-round evaluation", "best": best, "hardware": snapshot()})
        before = evaluate_v2(model, processor, eval_rows, consensus_rows=consensus_rows, intervention_rows=intervention_rows)
        training_rows = select_training_rows(rows, round_idx)
        append_jsonl(METRICS_V3_FILE, {"type": "eval_before", "round": round_idx, "timestamp": time.time(), **compact_metrics(before), "hardware": snapshot()})
        write_json(STATUS_V3_FILE, {"state": "training", "round": round_idx, "message": f"training on {len(training_rows)} weighted examples", "best": best, "hardware": snapshot()})
        avg_loss = train_microbatches(model, processor, training_rows, args.steps_per_round, args.device)

        write_json(STATUS_V3_FILE, {"state": "evaluating_after", "round": round_idx, "message": "post-round evaluation", "best": best, "hardware": snapshot()})
        after = evaluate_v2(model, processor, eval_rows, consensus_rows=consensus_rows, intervention_rows=intervention_rows)
        save_hard_examples(after)
        quality = after["quality"]
        guard_score = fast_guard.score(model, processor) if fast_guard else None
        if fast_guard is not None:
            if quality > best["quality"]:
                best = {"quality": quality, "round": round_idx, **compact_metrics(after)}
            keep = guard_score["total"] >= best_guard["total"] - GUARD_TOLERANCE
            if keep and guard_score["total"] > best_guard["total"]:
                best_guard = {"total": guard_score["total"], "round": round_idx, **guard_score}
                save_adapter(model, processor, BEST_ADAPTER_V3_DIR)
            elif not keep:
                append_log(f"v3 round {round_idx} guard regression detected; restoring best adapter from guard round {best_guard['round']}")
                restore_adapter(model, BEST_ADAPTER_V3_DIR)
        else:
            keep = quality >= before["quality"] - REGRESSION_TOLERANCE and quality >= best["quality"] - REGRESSION_TOLERANCE
            if keep and quality > best["quality"]:
                best = {"quality": quality, "round": round_idx, **compact_metrics(after)}
                save_adapter(model, processor, BEST_ADAPTER_V3_DIR)
            elif not keep:
                append_log(f"v3 round {round_idx} regression detected; restoring best adapter from round {best['round']}")
                restore_adapter(model, BEST_ADAPTER_V3_DIR)

        if round_idx % args.save_every == 0:
            save_adapter(model, processor, ADAPTER_V3_DIR / f"round_{round_idx:03d}")

        record = {
            "type": "round_v3",
            "dataset_fingerprint": dataset_fingerprint,
            "round": round_idx,
            "timestamp": time.time(),
            "elapsed_s": round(time.time() - round_start, 3),
            "avg_loss": avg_loss,
            **{f"before_{k}": v for k, v in compact_metrics(before).items()},
            **{f"after_{k}": v for k, v in compact_metrics(after).items()},
            "kept": keep,
            "best": best,
            "guard_score": guard_score,
            "best_guard": best_guard if fast_guard else None,
            "hardware": snapshot(),
            "sample_predictions": after.get("visual_predictions", [])[:3],
        }
        append_jsonl(ROUNDS_V3_FILE, record)
        summarize_round(record, previous=locals().get("previous_round"))
        previous_round = record
        append_jsonl(METRICS_V3_FILE, {"type": "eval_after", "round": round_idx, "timestamp": time.time(), **compact_metrics(after), "hardware": snapshot()})
        write_json(STATUS_V3_FILE, {
            "state": "running",
            "round": round_idx,
            "message": f"v3 round {round_idx} complete",
            "best": best,
            "guard_score": guard_score,
            "best_guard": best_guard if fast_guard else None,
            "current": compact_metrics(after),
            "loss": avg_loss,
            "elapsed_s": time.time() - start,
            "hardware": snapshot(),
        })
        guard_part = f", guard={guard_score['total']:.3f}" if guard_score is not None else ""
        append_log(
            f"v3 round {round_idx}: loss={avg_loss:.4f}, visual={after['visual_exact']:.3f}, quality={quality:.3f}, "
            f"grounding={after['visual_dependence']:.3f}, hallucination_fp={after['hallucination_fp']:.3f}{guard_part}, kept={keep}"
        )
        if args.duration_minutes and (time.time() - start) / 60 >= args.duration_minutes:
            append_log("v3 duration limit reached")
            break

    if test_rows:
        final = evaluate_v2(model, processor, test_rows, consensus_rows=test_rows[:EVAL_CONSENSUS_SAMPLES], intervention_rows=test_rows[:EVAL_INTERVENTION_SAMPLES])
        write_json(FINAL_TEST_V3_FILE, compact_metrics(final))
        append_log(f"v3 final test: {compact_metrics(final)}")
    write_json(STATUS_V3_FILE, {"dataset_fingerprint": dataset_fingerprint, "state": "completed", "message": "v3 self-iterating loop completed", "best": best, "best_guard": best_guard if fast_guard else None, "elapsed_s": time.time() - start, "hardware": snapshot()})
    append_log(f"v3 training completed; best={best}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--steps-per-round", type=int, default=MAX_STEPS_PER_ROUND)
    parser.add_argument("--duration-minutes", type=int, default=240)
    parser.add_argument("--save-every", type=int, default=SAVE_EVERY_ROUND)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--resume-adapter", default="")
    run(parser.parse_args())

