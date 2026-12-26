from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd

from infer import load_model
from run_top_benchmarks import BENCH, exact_any, generate_vqa, image_from_value, numeric_score

ROOT = Path(__file__).resolve().parent.parent
MATHVISTA = BENCH / "mathvista" / "testmini.parquet"
CHARTQA = BENCH / "chartqa" / "test.parquet"
MATH_IDX = [0, 9, 18, 27, 36, 45]
CHART_IDX = [0, 8, 16, 24, 32, 40]
OUT = ROOT / "runs" / "e3" / "audit.json"


def probe_rows():
    return pd.read_parquet(MATHVISTA).iloc[MATH_IDX], pd.read_parquet(CHARTQA).iloc[CHART_IDX]


def eval_probes(model, processor, mv, cq) -> list[dict]:
    items = []
    for _, r in mv.iterrows():
        prompt = str(r["query"])
        image = image_from_value(r.get("decoded_image"))
        pred = generate_vqa(model, processor, r, prompt, image, max_new_tokens=32)
        items.append({"kind": "mathvista", "id": str(r.get("id")), "truth": str(r["answer"]), "prediction": pred, "score": numeric_score(pred, str(r["answer"]))})
    for _, r in cq.iterrows():
        prompt = str(r["query"]) + " Answer briefly with only the answer."
        image = image_from_value(r.get("image"))
        pred = generate_vqa(model, processor, r, prompt, image, max_new_tokens=32)
        labels = list(r["label"]) if hasattr(r["label"], "__iter__") and not isinstance(r["label"], str) else [r["label"]]
        items.append({"kind": "chartqa", "id": str(r.get("id", len(items))), "truth": labels, "prediction": pred, "score": exact_any(pred, labels)})
    return items


def main() -> None:
    candidates = [
        ("base", None),
        ("stage1_adapter", ROOT / "artifacts" / "best_adapter_v3"),
        ("p3_adapter", ROOT / "artifacts" / "p3_pilot" / "best_adapter"),
        ("e1_chart", ROOT / "artifacts" / "e1" / "chart" / "best_adapter"),
        ("e1_math", ROOT / "artifacts" / "e1" / "math" / "best_adapter"),
    ]
    mv, cq = probe_rows()
    results = []
    started = time.time()
    for name, adapter in candidates:
        model, processor = load_model(load_adapter=adapter is not None, adapter_dir=adapter)
        items = eval_probes(model, processor, mv, cq)
        acc = sum(i["score"] for i in items) / max(1, len(items))
        results.append({"candidate": name, "probe_accuracy": acc, "items": items})
        print(f"{name}: probe_accuracy={acc:.4f}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"created": time.time(), "probe_indices": {"mathvista": MATH_IDX, "chartqa": CHART_IDX}, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total elapsed {time.time() - started:.1f}s -> {OUT}")


if __name__ == "__main__":
    main()
