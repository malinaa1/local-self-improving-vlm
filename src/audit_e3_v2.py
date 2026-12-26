from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

from infer import load_model
from run_top_benchmarks import BENCH, exact_any, extract_code, generate_text, generate_vqa, image_from_value, numeric_score

ROOT = Path(__file__).resolve().parent.parent
BASE_RESULTS = ROOT / "runs" / "benchmark_results_base.json"
OUT = ROOT / "runs" / "e3" / "audit_v2.json"


def select_indices(items: list[dict], field: str, pos: int, neg: int) -> list[int]:
    pos_idx = [i for i, it in enumerate(items) if bool(it.get(field))]
    neg_idx = [i for i, it in enumerate(items) if not bool(it.get(field))]
    return (pos_idx[:pos] + neg_idx[:neg])[: pos + neg]


def derive_probes() -> dict[str, list[int]]:
    data = json.loads(BASE_RESULTS.read_text(encoding="utf-8"))
    probes = {}
    for row in data["results"]:
        name = row.get("benchmark")
        if name == "MathVista-testmini":
            probes["mathvista"] = select_indices(row.get("items", []), "score", 5, 5)
        elif name == "ChartQA-test":
            probes["chartqa"] = select_indices(row.get("items", []), "score", 5, 5)
        elif name == "HumanEval":
            probes["humaneval"] = select_indices(row.get("items", []), "passed", 5, 5)
    return probes


def eval_code_row(model, processor, r) -> dict:
    prompt = str(r["prompt"]) + "\n\nComplete the function. Return only Python code."
    test_code = str(r["test"]) + f"\ncheck({r['entry_point']})\n"
    output = generate_text(model, processor, prompt, max_new_tokens=220)
    code = extract_code(output)
    if "def " not in code:
        code = str(r["prompt"]) + "\n" + code
    script = code + "\n\n" + test_code
    ok = False
    detail = ""
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(script)
            tmp = f.name
        proc = subprocess.run([sys.executable, tmp], capture_output=True, text=True, timeout=8)
        ok = proc.returncode == 0
        detail = (proc.stderr or proc.stdout)[-200:]
        Path(tmp).unlink(missing_ok=True)
    except Exception as exc:
        detail = str(exc)
    return {"score": 1.0 if ok else 0.0, "prediction": output[:200], "detail": detail}


def evaluate_candidate(model, processor, probes: dict[str, list[int]]) -> dict:
    out = {}
    mv = pd.read_parquet(BENCH / "mathvista" / "testmini.parquet")
    for i in probes["mathvista"]:
        r = mv.iloc[i]
        pred = generate_vqa(model, processor, r, str(r["query"]), image_from_value(r.get("decoded_image")), max_new_tokens=32)
        out[f"mathvista_{i}"] = {"score": numeric_score(pred, str(r["answer"])), "prediction": pred}
    cq = pd.read_parquet(BENCH / "chartqa" / "test.parquet")
    for i in probes["chartqa"]:
        r = cq.iloc[i]
        pred = generate_vqa(model, processor, r, str(r["query"]) + " Answer briefly with only the answer.", image_from_value(r.get("image")), max_new_tokens=32)
        labels = list(r["label"]) if hasattr(r["label"], "__iter__") and not isinstance(r["label"], str) else [r["label"]]
        out[f"chartqa_{i}"] = {"score": exact_any(pred, labels), "prediction": pred}
    he = pd.read_parquet(BENCH / "code" / "humaneval.parquet")
    for i in probes["humaneval"]:
        out[f"humaneval_{i}"] = eval_code_row(model, processor, he.iloc[i])
    return out


def summarize(items: dict) -> dict:
    by_kind: dict[str, list[float]] = {}
    for key, val in items.items():
        kind = key.split("_")[0]
        by_kind.setdefault(kind, []).append(float(val["score"]))
    kinds = {k: sum(v) / len(v) for k, v in by_kind.items()}
    total = sum(float(v["score"]) for v in items.values()) / max(1, len(items))
    return {"by_kind": kinds, "total": total}


def main() -> None:
    probes = derive_probes()
    print("probes:", {k: len(v) for k, v in probes.items()}, flush=True)
    candidates = [
        ("base", None),
        ("stage1_adapter", ROOT / "artifacts" / "best_adapter_v3"),
        ("p3_adapter", ROOT / "artifacts" / "p3_pilot" / "best_adapter"),
    ]
    results = []
    started = time.time()
    for name, adapter in candidates:
        model, processor = load_model(load_adapter=adapter is not None, adapter_dir=adapter)
        items = evaluate_candidate(model, processor, probes)
        results.append({"candidate": name, "items": items, **summarize(items)})
        print(name, summarize(items), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"created": time.time(), "probes": probes, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total elapsed {time.time() - started:.1f}s -> {OUT}")


if __name__ == "__main__":
    main()
