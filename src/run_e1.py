from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E1_ARTIFACTS = ROOT / "artifacts" / "e1"
E1_RUNS = ROOT / "runs" / "e1"
BASE_BASELINE = ROOT / "runs" / "benchmark_results_base.json"
JOINT_GATE = ROOT / "runs" / "p3_pilot" / "gate_result.json"


def base_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return env


def train_env(dataset: Path, run_dir: Path, artifact_dir: Path) -> dict[str, str]:
    env = base_env()
    env["DATASET_V3_FILE"] = str(dataset)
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


def train(name: str, dataset: Path) -> int:
    run_dir = E1_RUNS / name
    artifact_dir = E1_ARTIFACTS / name
    run_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    env = train_env(dataset, run_dir, artifact_dir)
    return run([
        sys.executable, "src/train_loop_v3.py",
        "--rounds", "6",
        "--steps-per-round", "6",
        "--duration-minutes", "40",
        "--save-every", "6",
        "--device", "cuda",
    ], env)


def score_of(result: dict) -> float | None:
    if "accuracy" in result:
        return float(result["accuracy"])
    if "pass_at_1" in result:
        return float(result["pass_at_1"])
    return None


def load_scores(path: Path) -> dict[str, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, float] = {}
    for row in data.get("results", []):
        name = row.get("benchmark")
        score = score_of(row)
        if name and score is not None:
            out[name] = score
    return out


def write_summary() -> None:
    base = load_scores(BASE_BASELINE)
    joint = load_scores(JOINT_GATE)
    chart = load_scores(E1_RUNS / "chartqa_chart.json")
    math = load_scores(E1_RUNS / "mathvista_math.json")
    rows = [
        ("MMMU-Accounting", base, joint, base),
        ("MMMU-Art", base, joint, base),
        ("MathVista-testmini", base, joint, math),
        ("ChartQA-test", base, joint, chart),
        ("HumanEval", base, joint, base),
        ("HumanEvalPlus", base, joint, base),
        ("MBPP-sanitized-test", base, joint, base),
        ("MBPPPlus", base, joint, base),
    ]
    table = []
    for name, base_map, joint_map, routed_map in rows:
        table.append({
            "benchmark": name,
            "base": base_map.get(name),
            "joint": joint_map.get(name),
            "routed": routed_map.get(name),
        })
    summary = {
        "protocol": "E1 v1: task-specific chart/math adapters + deterministic routing vs joint fine-tune; code and MMMU use the base model in the routed condition.",
        "table": table,
    }
    out = E1_RUNS / "summary.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main() -> int:
    E1_RUNS.mkdir(parents=True, exist_ok=True)
    E1_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    rc = run([sys.executable, "src/split_task_datasets.py"], base_env())
    if rc != 0:
        return rc
    rc = train("chart", ROOT / "data" / "dataset_chart.jsonl")
    if rc != 0:
        return rc
    rc = train("math", ROOT / "data" / "dataset_math.jsonl")
    if rc != 0:
        return rc
    env = base_env()
    rc = run([
        sys.executable, "src/run_all_benchmarks.py",
        "--benchmarks", "chartqa-test",
        "--adapter", str(E1_ARTIFACTS / "chart" / "best_adapter"),
        "--out", str(E1_RUNS / "chartqa_chart.json"),
    ], env)
    if rc != 0:
        return rc
    rc = run([
        sys.executable, "src/run_all_benchmarks.py",
        "--benchmarks", "mathvista-testmini",
        "--adapter", str(E1_ARTIFACTS / "math" / "best_adapter"),
        "--out", str(E1_RUNS / "mathvista_math.json"),
    ], env)
    if rc != 0:
        return rc
    write_summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
