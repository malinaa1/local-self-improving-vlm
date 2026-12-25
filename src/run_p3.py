from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P3_RUNS = ROOT / "runs" / "p3_pilot"
P3_ARTIFACTS = ROOT / "artifacts" / "p3_pilot"
DATASET = ROOT / "data" / "dataset_p3.jsonl"
BASE_BASELINE = ROOT / "runs" / "benchmark_results_base.json"


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["DATASET_V3_FILE"] = str(DATASET)
    env["STATUS_V3_FILE"] = str(P3_RUNS / "status_v3.json")
    env["ROUNDS_V3_FILE"] = str(P3_RUNS / "rounds_v3.jsonl")
    env["METRICS_V3_FILE"] = str(P3_RUNS / "metrics_v3.jsonl")
    env["HARD_V3_FILE"] = str(P3_RUNS / "hard_v3.jsonl")
    env["LESSONS_V3_FILE"] = str(P3_RUNS / "lessons_v3.jsonl")
    env["LESSONS_MD"] = str(P3_RUNS / "lessons_v3.md")
    env["ADAPTER_V3_DIR"] = str(P3_ARTIFACTS / "adapters")
    env["BEST_ADAPTER_V3_DIR"] = str(P3_ARTIFACTS / "best_adapter")
    env["FINAL_TEST_V3_FILE"] = str(P3_RUNS / "final_test_v3.json")
    env["LEARNING_RATE_A"] = "1e-5"
    env["LEARNING_RATE_B"] = "4e-5"
    env["EVAL_SAMPLES"] = "24"
    env["EVAL_CONSENSUS_SAMPLES"] = "6"
    env["EVAL_INTERVENTION_SAMPLES"] = "12"
    return env


def run(cmd: list[str], env: dict[str, str]) -> int:
    print("running:", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(ROOT), env=env)


def main() -> int:
    P3_RUNS.mkdir(parents=True, exist_ok=True)
    P3_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    env = build_env()
    python = sys.executable

    rc = run([python, "src/data_gen_p3.py", "--rounds", "20"], env)
    if rc != 0:
        return rc
    rc = run([
        python, "src/train_loop_v3.py",
        "--rounds", "8",
        "--steps-per-round", "6",
        "--duration-minutes", "45",
        "--save-every", "4",
        "--device", "cuda",
    ], env)
    if rc != 0:
        return rc
    return run([
        python, "src/gate.py",
        "--adapter", str(P3_ARTIFACTS / "best_adapter"),
        "--baseline", str(BASE_BASELINE),
        "--out", str(P3_RUNS / "gate_result.json"),
    ], env)


if __name__ == "__main__":
    raise SystemExit(main())
