from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

from config import DASHBOARD_PORT, ROOT, RUNS_DIR

def main():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["DATASET_V3_FILE"] = str(ROOT / "data" / "dataset_stage1.jsonl")
    env["LEARNING_RATE_A"] = "8e-6"
    env["LEARNING_RATE_B"] = "3e-5"
    env["EVAL_SAMPLES"] = "50"
    env["EVAL_CONSENSUS_SAMPLES"] = "8"
    env["EVAL_INTERVENTION_SAMPLES"] = "20"
    python = sys.executable
    dashboard = subprocess.Popen([python, "src/dashboard.py"], cwd=str(ROOT), env=env, creationflags=subprocess.CREATE_NO_WINDOW, stdout=(RUNS_DIR/"dashboard_stage1.out.log").open("a",encoding="utf-8"), stderr=(RUNS_DIR/"dashboard_stage1.err.log").open("a",encoding="utf-8"))
    print(f"stage1 dashboard pid={dashboard.pid} url=http://127.0.0.1:{DASHBOARD_PORT}", flush=True)
    time.sleep(2)
    try:
        return subprocess.call([python, "src/train_loop_v3.py", "--rounds", "120", "--steps-per-round", "10", "--duration-minutes", "120", "--save-every", "3", "--resume-adapter", str(ROOT/"artifacts/best_adapter_v3")], cwd=str(ROOT), env=env)
    finally:
        print(f"stage1 dashboard remains at http://127.0.0.1:{DASHBOARD_PORT}", flush=True)

if __name__ == "__main__":
    raise SystemExit(main())
