from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from infer import load_model
from run_top_benchmarks import BENCH, run_code, run_multimodal

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "runs" / "benchmark_results.json"

BENCHMARKS = {
    "mmmu-accounting": ("multimodal", BENCH / "mmmu" / "accounting_validation.parquet", 30, "mmmu"),
    "mmmu-art": ("multimodal", BENCH / "mmmu" / "art_validation.parquet", 30, "mmmu"),
    "mathvista-testmini": ("multimodal", BENCH / "mathvista" / "testmini.parquet", 50, "mathvista"),
    "chartqa-test": ("multimodal", BENCH / "chartqa" / "test.parquet", 50, "chartqa"),
    "humaneval": ("code", BENCH / "code" / "humaneval.parquet", 30, "humaneval"),
    "humanevalplus": ("code", BENCH / "code" / "humanevalplus.parquet", 30, "humaneval"),
    "mbpp-sanitized": ("code", BENCH / "code" / "mbpp_test.parquet", 30, "mbpp"),
    "mbppplus": ("code", BENCH / "code" / "mbppplus.parquet", 30, "mbppplus"),
}

LABELS = {
    "mmmu-accounting": "MMMU-Accounting",
    "mmmu-art": "MMMU-Art",
    "mathvista-testmini": "MathVista-testmini",
    "chartqa-test": "ChartQA-test",
    "humaneval": "HumanEval",
    "humanevalplus": "HumanEvalPlus",
    "mbpp-sanitized": "MBPP-sanitized-test",
    "mbppplus": "MBPPPlus",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all 8 public benchmarks in one reproducible command.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--benchmarks", nargs="*", default=list(BENCHMARKS), help="subset of benchmark keys")
    parser.add_argument("--smoke", action="store_true", help="run 2 samples per benchmark for a fast pipeline check")
    parser.add_argument("--limit", type=int, default=None, help="override the sample count for every benchmark")
    parser.add_argument("--base-only", action="store_true", help="evaluate the base model without loading best_adapter_v3")
    parser.add_argument("--adapter", default="", help="adapter directory to evaluate; defaults to best_adapter_v3 unless --base-only")
    args = parser.parse_args()

    keys = [k for k in args.benchmarks if k in BENCHMARKS]
    unknown = [k for k in args.benchmarks if k not in BENCHMARKS]
    if unknown:
        print(f"unknown benchmark keys ignored: {unknown}")
    if not keys:
        raise SystemExit("no valid benchmark keys requested")

    adapter_dir = None if args.base_only else (Path(args.adapter) if args.adapter else None)
    model, processor = load_model(load_adapter=adapter_dir is not None, adapter_dir=adapter_dir)
    results = []
    started = time.time()
    for key in keys:
        kind, path, default_limit, bench_kind = BENCHMARKS[key]
        limit = args.limit or (2 if args.smoke else default_limit)
        if kind == "multimodal":
            result = run_multimodal(model, processor, LABELS[key], path, limit, bench_kind)
        else:
            result = run_code(model, processor, LABELS[key], path, limit, bench_kind)
        results.append(result)
        payload = {
            "created": time.time(),
            "model": "Qwen2.5-VL-3B-Instruct",
            "adapter": "none" if adapter_dir is None else str(adapter_dir),
            "smoke": bool(args.smoke),
            "results": results,
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps([{k: v for k, v in r.items() if k != "items"} for r in results], ensure_ascii=False, indent=2))
    print(f"total elapsed {time.time() - started:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
