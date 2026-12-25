from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = (ROOT / "runs" / "download_v3.out.log").open("a", encoding="utf-8")
err = (ROOT / "runs" / "download_v3.err.log").open("a", encoding="utf-8")
proc = subprocess.Popen([sys.executable, "src/download_model_v3.py"], cwd=str(ROOT), stdout=out, stderr=err, creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS)
(ROOT / "runs" / "download_v3.pid").write_text(str(proc.pid), encoding="ascii")
print(proc.pid)
