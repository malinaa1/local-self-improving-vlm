from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
RUNS.mkdir(exist_ok=True)
out = (RUNS / "training.out.log").open("a", encoding="utf-8")
err = (RUNS / "training.err.log").open("a", encoding="utf-8")
cmd = [
    sys.executable,
    "src/run_all.py",
    "--rounds", "200",
    "--steps-per-round", "18",
    "--duration-minutes", "240",
    "--save-every", "3",
]
proc = subprocess.Popen(
    cmd,
    cwd=str(ROOT),
    stdout=out,
    stderr=err,
    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
)
(RUNS / "training.pid").write_text(str(proc.pid), encoding="ascii")
(RUNS / "training_process.json").write_text(
    json.dumps(
        {
            "pid": proc.pid,
            "url": "http://127.0.0.1:7860",
            "started": datetime.now().isoformat(timespec="seconds"),
            "command": cmd,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
print(json.dumps({"pid": proc.pid, "url": "http://127.0.0.1:7860"}, ensure_ascii=False))
