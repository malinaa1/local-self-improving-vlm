from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from guard_core import BASELINE_FILE, compare, evaluate_candidate, load_baseline, load_probes, summarize
from infer import load_model


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the calibrated held-out guard probes on a candidate model.")
    parser.add_argument("--adapter", default="", help="adapter directory; omit for base model only")
    parser.add_argument("--tolerance", type=float, default=0.05, help="allowed per-dimension drop as a fraction")
    parser.add_argument("--out", type=Path, default=Path("runs/guard_result.json"))
    args = parser.parse_args()

    probes = load_probes()
    baseline = load_baseline()
    adapter_dir = Path(args.adapter) if args.adapter else None
    model, processor = load_model(load_adapter=adapter_dir is not None, adapter_dir=adapter_dir)
    started = time.time()
    items = evaluate_candidate(model, processor, probes)
    summary = summarize(items)
    verdict = compare(summary, baseline["summary"], args.tolerance)
    report = {
        "created": time.time(),
        "candidate_adapter": str(adapter_dir) if adapter_dir else "none (base model)",
        "baseline_file": str(BASELINE_FILE),
        "summary": summary,
        "baseline_summary": baseline["summary"],
        **verdict,
        "items": items,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    printable = {k: v for k, v in report.items() if k != "items"}
    print(json.dumps(printable, ensure_ascii=False, indent=2))
    print(f"total elapsed {time.time() - started:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
