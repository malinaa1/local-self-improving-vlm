from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

root = Path.cwd()
runs = root / "runs"
archive = runs / "session_20261224_end"
archive.mkdir(exist_ok=True)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    return rows

status_path = runs / "status_v3.json"
rounds_path = runs / "rounds_v3.jsonl"
lessons_path = runs / "lessons_v3.jsonl"
hard_path = runs / "hard_v3.jsonl"
status = read_json(status_path)
rounds = read_jsonl(rounds_path)
last = rounds[-1] if rounds else {}
best = status.get("best") or last.get("best") or {}
now = datetime.now(timezone.utc).isoformat()
summary = {
    "stopped_at": now,
    "reason": "user requested end of today's training session",
    "schema": "v3",
    "model": "Qwen/Qwen2.5-VL-3B-Instruct",
    "base_model": str(root / "artifacts/base_model_v3"),
    "best_adapter": str(root / "artifacts/best_adapter_v3"),
    "dataset": str(root / "data/dataset_v3.jsonl"),
    "completed_rounds": len(rounds),
    "last_recorded_round": last.get("round"),
    "best": best,
    "last_round": {k: last.get(k) for k in [
        "round", "avg_loss", "after_quality", "after_visual_exact",
        "after_visual_semantic", "after_text_exact", "after_visual_dependence",
        "after_hallucination_fp", "kept"
    ] if k in last},
    "resume_command": r".\.venv\Scripts\python.exe src\launch_background_v3.py",
    "resume_note": "明天继续使用 v3 训练；当前最佳 adapter 已保留。",
}
for name in ["status_v3.json", "rounds_v3.jsonl", "metrics_v3.jsonl", "hard_v3.jsonl", "lessons_v3.jsonl", "lessons_v3.md", "final_test_v3.json"]:
    src = runs / name
    if src.exists():
        shutil.copy2(src, archive / name)
(archive / "session_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
(runs / "RESUME_TOMORROW.md").write_text(
    "# 明日继续训练\n\n"
    f"- 停止时间：{now}\n"
    f"- 已完成轮次：{len(rounds)}\n"
    f"- 最佳轮次：{best.get('round')}\n"
    f"- 最佳综合质量：{best.get('quality')}\n"
    "- 最佳 Adapter：`artifacts/best_adapter_v3`\n"
    "- 继续命令：`.\.venv\Scripts\python.exe src\launch_background_v3.py`\n",
    encoding="utf-8",
)
status_out = {
    **status,
    "state": "stopped_by_user",
    "message": "今日训练已停止，明日继续",
    "stopped_at": now,
    "best": best,
    "resume_command": summary["resume_command"],
    "control": {"running": False, "paused": False},
}
status_path.write_text(json.dumps(status_out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
