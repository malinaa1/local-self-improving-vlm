from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from infer import load_model
from run_top_benchmarks import run_code, run_multimodal
from run_all_benchmarks import BENCHMARKS, LABELS

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASELINE = ROOT / "runs" / "benchmark_results_base.json"
DEFAULT_OUT = ROOT / "runs" / "gate_result.json"


def score_of(result: dict) -> float | None:
    if "accuracy" in result:
        return float(result["accuracy"])
    if "pass_at_1" in result:
        return float(result["pass_at_1"])
    return None


def load_baseline(path: Path) -> dict[str, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, float] = {}
    for row in data.get("results", []):
        name = row.get("benchmark")
        score = score_of(row)
        if name and score is not None:
            out[name] = score
    return out


def compare(results: list[dict], baseline: dict[str, float], tolerance: float) -> dict:
    rows = []
    regressed = []
    for row in results:
        name = row.get("benchmark")
        candidate = score_of(row)
        if name is None or candidate is None:
            continue
        reference = baseline.get(name)
        delta = None if reference is None else candidate - reference
        passed = True if (reference is None or delta is None) else delta >= -tolerance
        if not passed:
            regressed.append(name)
        rows.append({
            "benchmark": name,
            "candidate": round(candidate, 4),
            "baseline": None if reference is None else round(reference, 4),
            "delta_pp": None if delta is None else round(delta * 100, 1),
            "pass": passed,
        })
    return {"verdict": "fail" if regressed else "pass", "regressed": regressed, "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the 8 public benchmarks and gate the result against a baseline.")
    parser.add_argument("--adapter", default="", help="adapter directory to evaluate; omit for base model only")
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE, help="reference results JSON")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--tolerance", type=float, default=0.03, help="allowed drop per benchmark as a fraction (0.03 = 3pp)")
    parser.add_argument("--benchmarks", nargs="*", default=list(BENCHMARKS), help="subset of benchmark keys")
    parser.add_argument("--smoke", action="store_true", help="run 2 samples per benchmark for a fast pipeline check")
    parser.add_argument("--limit", type=int, default=None, help="override the sample count for every benchmark")
    args = parser.parse_args()

    keys = [k for k in args.benchmarks if k in BENCHMARKS]
    unknown = [k for k in args.benchmarks if k not in BENCHMARKS]
    if unknown:
        print(f"unknown benchmark keys ignored: {unknown}")
    if not keys:
        raise SystemExit("no valid benchmark keys requested")

    adapter_dir = Path(args.adapter) if args.adapter else None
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
        partial = {"partial": True, "candidate_adapter": str(adapter_dir) if adapter_dir else "none (base model)", "results": results}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(partial, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.smoke:
        report = {
            "created": time.time(),
            "candidate_adapter": str(adapter_dir) if adapter_dir else "none (base model)",
            "mode": "smoke",
            "verdict": "smoke",
            "results": results,
        }
    else:
        baseline = load_baseline(args.baseline)
        comparison = compare(results, baseline, args.tolerance)
        report = {
            "created": time.time(),
            "candidate_adapter": str(adapter_dir) if adapter_dir else "none (base model)",
            "baseline_file": str(args.baseline),
            "tolerance": args.tolerance,
            **comparison,
            "results": results,
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    printable = {k: v for k, v in report.items() if k != "results"}
    print(json.dumps(printable, ensure_ascii=False, indent=2))
    print(f"total elapsed {time.time() - started:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
