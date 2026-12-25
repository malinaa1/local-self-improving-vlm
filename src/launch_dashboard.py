from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
out = (RUNS / "dashboard.out.log").open("a", encoding="utf-8")
err = (RUNS / "dashboard.err.log").open("a", encoding="utf-8")
proc = subprocess.Popen(
    [sys.executable, "src/dashboard.py"],
    cwd=str(ROOT),
    stdout=out,
    stderr=err,
    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
)
(RUNS / "dashboard.pid").write_text(str(proc.pid), encoding="ascii")
print(json.dumps({"pid": proc.pid, "url": "http://127.0.0.1:7860"}))
