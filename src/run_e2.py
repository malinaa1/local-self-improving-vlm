from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E2_ARTIFACTS = ROOT / "artifacts" / "e2"
E2_RUNS = ROOT / "runs" / "e2"
GUARD_BASELINE = ROOT / "data" / "guard_baseline.json"
DATASET = ROOT / "data" / "dataset_e2.jsonl"


def base_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return env


def train_env(run_dir: Path, artifact_dir: Path) -> dict[str, str]:
    env = base_env()
    env["DATASET_V3_FILE"] = str(DATASET)
    env["STATUS_V3_FILE"] = str(run_dir / "status_v3.json")
    env["ROUNDS_V3_FILE"] = str(run_dir / "rounds_v3.jsonl")
    env["METRICS_V3_FILE"] = str(run_dir / "metrics_v3.jsonl")
    env["HARD_V3_FILE"] = str(run_dir / "hard_v3.jsonl")
    env["LESSONS_V3_FILE"] = str(run_dir / "lessons_v3.jsonl")
    env["LESSONS_MD"] = str(run_dir / "lessons_v3.md")
    env["ADAPTER_V3_DIR"] = str(artifact_dir / "adapters")
    env["BEST_ADAPTER_V3_DIR"] = str(artifact_dir / "best_adapter")
    env["FINAL_TEST_V3_FILE"] = str(run_dir / "final_test_v3.json")
    env["LEARNING_RATE_A"] = "1e-5"
    env["LEARNING_RATE_B"] = "4e-5"
    env["EVAL_SAMPLES"] = "24"
    env["EVAL_CONSENSUS_SAMPLES"] = "6"
    env["EVAL_INTERVENTION_SAMPLES"] = "12"
    return env


def run(cmd: list[str], env: dict[str, str]) -> int:
    print("running:", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(ROOT), env=env)


def wait_for_baseline(timeout_s: int = 7200) -> None:
    deadline = time.time() + timeout_s
    while not GUARD_BASELINE.exists():
        if time.time() > deadline:
            raise RuntimeError("guard baseline was not ready in time")
        time.sleep(20)


def main() -> int:
    E2_RUNS.mkdir(parents=True, exist_ok=True)
    E2_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    wait_for_baseline()
    rc = run([sys.executable, "src/data_gen_e2.py"], base_env())
    if rc != 0:
        return rc
    rc = run([
        sys.executable, "src/train_loop_v3.py",
        "--rounds", "6",
        "--steps-per-round", "6",
        "--duration-minutes", "40",
        "--save-every", "6",
        "--device", "cuda",
    ], train_env(E2_RUNS, E2_ARTIFACTS))
    if rc != 0:
        return rc
    return run([
        sys.executable, "src/guard.py",
        "--adapter", str(E2_ARTIFACTS / "best_adapter"),
        "--out", str(E2_RUNS / "guard_result.json"),
    ], base_env())


if __name__ == "__main__":
    raise SystemExit(main())
