from pathlib import Path
p = Path("src/train_loop_v3.py")
s = p.read_text(encoding="utf-8")
s = s.replace('if resume_adapter is None and previous_status.get("state") == "stopped_by_user":', 'if resume_adapter is None and (previous_rounds or previous_status.get("state") in {"stopped_by_user", "completed"}):')
p.write_text(s, encoding="utf-8")
