from pathlib import Path
p = Path("src/train_loop_v3.py")
s = p.read_text(encoding="utf-8").replace('append_log(f"v3 completed; best={best}")', 'append_log(f"v3 training completed; best={best}")')
s = s.replace('append_log(f"v3 completed; best={best}")', 'append_log(f"v3 training completed; best={best}")')
s = s.replace('{"state": "completed", "message": "v2 self-iterating loop completed"', '{"state": "completed", "message": "v3 self-iterating loop completed"')
p.write_text(s, encoding="utf-8")
