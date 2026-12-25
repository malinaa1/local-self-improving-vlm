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
    parser.add_argument("--rounds", type=int, default=200)
    parser.add_argument("--steps-per-round", type=int, default=18)
    parser.add_argument("--duration-minutes", type=int, default=240)
    parser.add_argument("--save-every", type=int, default=3)
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    python = sys.executable

    if not args.skip_download:
        run([python, "src/download_model.py"], env=env)
    run([python, "src/data_gen.py", "--train", "192", "--eval", "64"], env=env)

    dashboard = subprocess.Popen(
        [python, "src/dashboard.py"],
        cwd=str(ROOT),
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=(RUNS_DIR / "dashboard.out.log").open("a", encoding="utf-8"),
        stderr=(RUNS_DIR / "dashboard.err.log").open("a", encoding="utf-8"),
    )
    print(f"dashboard pid={dashboard.pid} url=http://127.0.0.1:{DASHBOARD_PORT}", flush=True)
    time.sleep(2)
    try:
        return run([
            python,
            "src/train_loop.py",
            "--rounds", str(args.rounds),
            "--steps-per-round", str(args.steps_per_round),
            "--duration-minutes", str(args.duration_minutes),
            "--save-every", str(args.save_every),
        ], env=env)
    finally:
        print(f"dashboard remains available at http://127.0.0.1:{DASHBOARD_PORT}; pid={dashboard.pid}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
