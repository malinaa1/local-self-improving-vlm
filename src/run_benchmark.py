from __future__ import annotations

import json
import time
from pathlib import Path

from eval_v2 import evaluate_v2
from infer import load_model
from state import read_jsonl, write_json

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "data" / "dataset_v3.jsonl"
OUT = ROOT / "runs" / "benchmark_v3_local.json"


def main():
    rows = [r for r in read_jsonl(DATASET) if r.get("split") == "test"]
    print(f"loaded {len(rows)} public-proxy test samples")
    model, processor = load_model()
    started = time.time()
    result = evaluate_v2(
        model,
        processor,
        rows,
        consensus_rows=rows[:10],
        intervention_rows=rows[:20],
    )
    result["benchmark_type"] = "local_public_proxy"
    result["source_note"] = "Synthetic + Twemoji capability benchmark. Not an official MMMU/MMBench/ChartQA submission."
    result["elapsed_s"] = round(time.time() - started, 2)
    write_json(OUT, result)
    print(json.dumps({k: result[k] for k in ["visual_exact", "visual_semantic", "visual_f1", "text_exact", "visual_dependence", "hallucination_fp", "quality", "elapsed_s"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
