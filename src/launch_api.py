from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
RUNS.mkdir(exist_ok=True)
out = (RUNS / "api.out.log").open("a", encoding="utf-8")
err = (RUNS / "api.err.log").open("a", encoding="utf-8")
proc = subprocess.Popen(
    [sys.executable, "src/serve_model.py"],
    cwd=str(ROOT),
    stdout=out,
    stderr=err,
    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
)
(RUNS / "api.pid").write_text(str(proc.pid), encoding="ascii")
print(proc.pid)
