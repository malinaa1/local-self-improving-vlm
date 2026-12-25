from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
out = (RUNS / "training_v3.out.log").open("a", encoding="utf-8")
err = (RUNS / "training_v3.err.log").open("a", encoding="utf-8")
cmd = [
    sys.executable,
    "src/run_all_v3.py",
    "--rounds", "120",
    "--steps-per-round", "10",
    "--duration-minutes", "120",
    "--save-every", "3",
]
proc = subprocess.Popen(
    cmd,
    cwd=str(ROOT),
    stdout=out,
    stderr=err,
    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
)
(RUNS / "training_v3.pid").write_text(str(proc.pid), encoding="ascii")
(RUNS / "training_v3_process.json").write_text(json.dumps({
    "pid": proc.pid,
    "url": "http://127.0.0.1:7860",
    "started": datetime.now().isoformat(timespec="seconds"),
    "command": cmd,
}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"pid": proc.pid, "url": "http://127.0.0.1:7860"}, ensure_ascii=False))

