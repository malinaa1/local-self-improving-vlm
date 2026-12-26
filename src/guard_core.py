from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from run_top_benchmarks import BENCH, exact_any, extract_code, generate_text, generate_vqa, image_from_value, numeric_score

ROOT = Path(__file__).resolve().parent.parent
PROBES_FILE = ROOT / "data" / "guard_probes.json"
BASELINE_FILE = ROOT / "data" / "guard_baseline.json"
BASE_RESULTS = ROOT / "runs" / "benchmark_results_base.json"


def select_indices(items: list[dict], field: str, pos: int, neg: int) -> list[int]:
    pos_idx = [i for i, it in enumerate(items) if bool(it.get(field))]
    neg_idx = [i for i, it in enumerate(items) if not bool(it.get(field))]
    return (pos_idx[:pos] + neg_idx[:neg])[: pos + neg]


def derive_probes(code_pos: int = 17, code_neg: int = 3) -> dict[str, list[int]]:
    data = json.loads(BASE_RESULTS.read_text(encoding="utf-8"))
    probes = {}
    for row in data["results"]:
        name = row.get("benchmark")
        if name == "MathVista-testmini":
            probes["mathvista"] = select_indices(row.get("items", []), "score", 5, 5)
        elif name == "ChartQA-test":
            probes["chartqa"] = select_indices(row.get("items", []), "score", 5, 5)
        elif name == "HumanEval":
            probes["humaneval"] = select_indices(row.get("items", []), "passed", code_pos, code_neg)
    return probes


def load_probes() -> dict[str, list[int]]:
    return json.loads(PROBES_FILE.read_text(encoding="utf-8"))


def save_probes(probes: dict[str, list[int]]) -> None:
    PROBES_FILE.parent.mkdir(parents=True, exist_ok=True)
    PROBES_FILE.write_text(json.dumps(probes, ensure_ascii=False, indent=2), encoding="utf-8")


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


def load_baseline() -> dict:
    return json.loads(BASELINE_FILE.read_text(encoding="utf-8"))


def compare(summary: dict, baseline: dict, tolerance: float) -> dict:
    rows = []
    regressed = []
    for kind in sorted(baseline["by_kind"]):
        base = baseline["by_kind"][kind]
        cand = summary["by_kind"].get(kind, 0.0)
        delta = cand - base
        passed = delta >= -tolerance
        if not passed:
            regressed.append(kind)
        rows.append({"kind": kind, "candidate": round(cand, 4), "baseline": round(base, 4), "delta_pp": round(delta * 100, 1), "pass": passed})
    total_delta = summary["total"] - baseline["total"]
    return {"verdict": "fail" if regressed or total_delta < -tolerance else "pass", "regressed": regressed, "total_delta_pp": round(total_delta * 100, 1), "rows": rows}
