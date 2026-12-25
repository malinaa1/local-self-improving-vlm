from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(r"D:\MOD\text").resolve()
TARGETS = [
    "artifacts/adapters", "artifacts/adapters_v2", "artifacts/best_adapter", "artifacts/best_adapter_v2",
    "artifacts/smoke_best_adapter_20261224", "artifacts/smoke_best_adapter_2_20261224",
    "artifacts/smoke_round_001_20261224", "artifacts/smoke_round_001_2_20261224",
    "artifacts/smoke_v3_best_adapter", "artifacts/smoke_v3_round_001",
    "artifacts/v3_before_opt_best_adapter", "artifacts/v3_before_opt_round_001",
    "data/dataset.jsonl", "data/dataset_v2.jsonl", "data/images",
    "runs/baseline_20261224", "runs/smoke_20261224", "runs/smoke_20261224_2",
    "runs/v2_final_20261224", "runs/v2_initial_20261224", "runs/v3_smoke_20261224",
    "runs/v3_before_optimization_20261224", "runs/v3_failed_semantic_import",
    "runs/training_v3.out.log", "runs/training_v3.err.log", "runs/training_v3.pid",
    "runs/training_v3_process.json", "runs/dashboard.out.log", "runs/dashboard.err.log",
    "runs/dashboard.pid", "runs/api.out.log", "runs/api.err.log", "runs/api.pid",
    "runs/download_v3.out.log", "runs/download_v3.err.log", "runs/download_v3.pid",
]
deleted = []
for rel in TARGETS:
    path = (ROOT / rel).resolve()
    if path == ROOT or not str(path).startswith(str(ROOT) + os.sep):
        raise RuntimeError(f"unsafe path: {path}")
    if path.exists():
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        deleted.append(rel)

adapter_root = ROOT / "artifacts" / "adapters_v3"
if adapter_root.exists():
    for path in sorted(adapter_root.glob("round_*"), reverse=True):
        resolved = path.resolve()
        if resolved == ROOT or not str(resolved).startswith(str(ROOT) + os.sep):
            raise RuntimeError(f"unsafe path: {resolved}")
        shutil.rmtree(resolved)
        deleted.append(f"artifacts/adapters_v3/{path.name}")

(ROOT / "data" / "deletion_manifest_result.json").write_text(
    json.dumps({"status": "archived-as-experiment-marker", "deleted": deleted}, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print(json.dumps({"deleted_count": len(deleted), "deleted": deleted}, ensure_ascii=False, indent=2))
