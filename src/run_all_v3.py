from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

from config import DASHBOARD_PORT, ROOT, RUNS_DIR


def run(cmd: list[str], env: dict | None = None) -> int:
    print("running:", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(ROOT), env=env)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=120)
    parser.add_argument("--steps-per-round", type=int, default=12)
    parser.add_argument("--duration-minutes", type=int, default=240)
    parser.add_argument("--save-every", type=int, default=3)
    args = parser.parse_args()

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["LEARNING_RATE_A"] = "1e-5"
    env["LEARNING_RATE_B"] = "4e-5"
    env["EVAL_SAMPLES"] = "50"
    env["EVAL_CONSENSUS_SAMPLES"] = "8"
    env["EVAL_INTERVENTION_SAMPLES"] = "20"
    python = sys.executable

    run([python, "src/collect_research_sources.py"], env=env)
    run([python, "src/collect_external_images.py"], env=env)
    run([python, "src/download_model_v3_modelscope.py"], env=env)
    run([python, "src/data_gen_v3.py", "--rounds", "40"], env=env)

    dashboard = subprocess.Popen(
        [python, "src/dashboard.py"],
        cwd=str(ROOT),
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=(RUNS_DIR / "dashboard_v3.out.log").open("a", encoding="utf-8"),
        stderr=(RUNS_DIR / "dashboard_v3.err.log").open("a", encoding="utf-8"),
    )
    print(f"v3 dashboard pid={dashboard.pid} url=http://127.0.0.1:{DASHBOARD_PORT}", flush=True)
    time.sleep(2)
    try:
        return run([
            python,
            "src/train_loop_v3.py",
            "--rounds", str(args.rounds),
            "--steps-per-round", str(args.steps_per_round),
            "--duration-minutes", str(args.duration_minutes),
            "--save-every", str(args.save_every),
        ], env=env)
    finally:
        print(f"v3 dashboard remains available at http://127.0.0.1:{DASHBOARD_PORT}; pid={dashboard.pid}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())



