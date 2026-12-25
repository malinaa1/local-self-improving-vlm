from __future__ import annotations

import ast
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
from PIL import Image

from infer import load_model

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "data" / "benchmarks"
OUT = ROOT / "runs" / "top_benchmark_results.json"


def image_from_value(value) -> Image.Image | None:
    if value is None:
        return None
    if isinstance(value, dict) and value.get("bytes"):
        return Image.open(io.BytesIO(value["bytes"])).convert("RGB")
    return None


def extract_code(text: str) -> str:
    blocks = re.findall(r"```(?:python)?\s*(.*?)```", text, flags=re.S | re.I)
    return (blocks[-1] if blocks else text).strip()


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.\-]+", " ", str(text).lower())).strip()


def exact_any(pred: str, labels) -> float:
    p = normalize(pred)
    if isinstance(labels, str):
        labels = [labels]
    return 1.0 if any(p == normalize(x) for x in labels) else 0.0


def numeric_score(pred: str, answer: str) -> float:
    nums = re.findall(r"-?\d+(?:\.\d+)?", str(pred).replace(",", ""))
    if not nums:
        return 0.0
    try:
        got = float(nums[-1]); gold = float(str(answer).strip())
        return 1.0 if abs(got - gold) <= max(1e-6, abs(gold) * 1e-6) else 0.0
    except Exception:
        return 0.0


def generate_text(model, processor, prompt: str, max_new_tokens: int = 256) -> str:
    messages = [{"role": "user", "content": prompt}]
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    enc = processor(text=[text], return_tensors="pt", padding=True)
    enc = {k: v.to("cuda") for k, v in enc.items()}
    import torch
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=processor.tokenizer.eos_token_id)
    return processor.tokenizer.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def generate_vqa(model, processor, row: dict, prompt: str, image: Image.Image, max_new_tokens: int = 32) -> str:
    image.thumbnail((896, 896), getattr(Image, "Resampling", Image).LANCZOS)
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    enc = processor(text=[text], images=[image], return_tensors="pt", padding=True)
    enc = {k: v.to("cuda") for k, v in enc.items()}
    import torch
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=processor.tokenizer.eos_token_id)
    text = processor.tokenizer.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass
    return text


def run_multimodal(model, processor, name: str, path: Path, limit: int, kind: str) -> dict:
    df = pd.read_parquet(path).head(limit)
    scored = []
    started = time.time()
    for _, r in df.iterrows():
        if kind == "mmmu":
            options = ast.literal_eval(r["options"]) if isinstance(r["options"], str) else list(r["options"])
            letters = "ABCDEFGH"[:len(options)]
            prompt = f"{r['question']}\nOptions:\n" + "\n".join(f"{letters[i]}. {options[i]}" for i in range(len(options))) + "\nAnswer with one option letter only."
            image = image_from_value(r.get("image_1"))
            gold = str(r["answer"])
        elif kind == "mathvista":
            prompt = str(r["query"])
            image = image_from_value(r.get("decoded_image"))
            gold = str(r["answer"])
        else:
            prompt = str(r["query"]) + " Answer briefly with only the answer."
            image = image_from_value(r.get("image"))
            gold = list(r["label"]) if hasattr(r["label"], "__iter__") and not isinstance(r["label"], str) else [r["label"]]
        if image is None:
            continue
        pred = generate_vqa(model, processor, r, prompt, image, max_new_tokens=16 if kind == "mmmu" else 32)
        if kind == "mathvista":
            score = numeric_score(pred, gold)
        elif kind == "mmmu":
            letter = re.findall(r"\b([A-H])\b", pred.upper())
            score = 1.0 if letter and letter[-1] == gold.strip().upper() else exact_any(pred, gold)
        else:
            score = exact_any(pred, gold)
        scored.append({"id": str(r.get("id", r.get("pid", len(scored)))), "truth": gold, "prediction": pred, "score": score})
    acc = sum(x["score"] for x in scored) / max(1, len(scored))
    return {"benchmark": name, "kind": kind, "samples": len(scored), "accuracy": acc, "elapsed_s": round(time.time()-started, 2), "items": scored}


def run_code(model, processor, name: str, path: Path, limit: int, kind: str) -> dict:
    df = pd.read_parquet(path).head(limit)
    rows = []
    started = time.time()
    for _, r in df.iterrows():
        if kind == "humaneval":
            prompt = str(r["prompt"]) + "\n\nComplete the function. Return only Python code."
            test_code = str(r["test"]) + f"\ncheck({r['entry_point']})\n"
            entry = str(r["entry_point"])
        elif kind == "mbppplus":
            test_code = str(r["test"]) + "\n"
            match = re.search(r"def\s+(\w+)\s*\(", str(r.get("code", "")))
            if not match:
                match = re.search(r"(?:assert|assertion)\s*\(\s*(\w+)\s*\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\n\n{r['prompt']}"
        else:
            tests = list(r["test_list"])
            test_code = "\n".join(str(x) for x in tests) + "\n"
            match = re.search(r"def\s+(\w+)\s*\(", str(r.get("code", "")))
            if not match:
                match = re.search(r"(?:assert|assertion)\s*\(\s*(\w+)\s*\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\n\n{r['prompt']}"
        output = generate_text(model, processor, prompt, max_new_tokens=220)
        code = extract_code(output)
        if "def " not in code:
            code = str(r["prompt"]) + "\n" + code
        script = code + "\n\n" + test_code
        ok = False; detail = ""
        try:
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
                f.write(script); temp = f.name
            proc = subprocess.run([sys.executable, temp], capture_output=True, text=True, timeout=8)
            ok = proc.returncode == 0
            detail = (proc.stderr or proc.stdout)[-300:]
            Path(temp).unlink(missing_ok=True)
        except Exception as exc:
            detail = str(exc)
        rows.append({"id": str(r.get("task_id", len(rows))), "passed": ok, "detail": detail, "output": output[:500]})
    passed = sum(x["passed"] for x in rows)
    return {"benchmark": name, "kind": kind, "samples": len(rows), "passed": passed, "pass_at_1": passed/max(1,len(rows)), "elapsed_s": round(time.time()-started, 2), "items": rows}


def main():
    model, processor = load_model()
    results = []
    results.append(run_multimodal(model, processor, "MMMU-Accounting", BENCH/"mmmu/accounting_validation.parquet", 30, "mmmu"))
    OUT.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    results.append(run_multimodal(model, processor, "MMMU-Art", BENCH/"mmmu/art_validation.parquet", 30, "mmmu"))
    OUT.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    results.append(run_multimodal(model, processor, "MathVista-testmini", BENCH/"mathvista/testmini.parquet", 50, "mathvista"))
    OUT.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    results.append(run_multimodal(model, processor, "ChartQA-test", BENCH/"chartqa/test.parquet", 50, "chartqa"))
    OUT.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    results.append(run_code(model, processor, "HumanEval", BENCH/"code/humaneval.parquet", 30, "humaneval"))
    OUT.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    results.append(run_code(model, processor, "MBPP-sanitized-test", BENCH/"code/mbpp_test.parquet", 30, "mbpp"))
    OUT.write_text(json.dumps({"created": time.time(), "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps([{k:v for k,v in r.items() if k != 'items'} for r in results], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

