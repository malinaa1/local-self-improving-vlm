from pathlib import Path
p=Path('src/train_loop_v3.py')
s=p.read_text(encoding='utf-8')
s=s.replace('import argparse\nimport json\n', 'import argparse\nimport hashlib\nimport json\n')
s=s.replace('''    previous_rounds = read_jsonl(ROUNDS_V3_FILE)
    previous_status = read_json(STATUS_V3_FILE) if STATUS_V3_FILE.exists() else {}
''', '''    previous_rounds = read_jsonl(ROUNDS_V3_FILE)
    previous_status = read_json(STATUS_V3_FILE) if STATUS_V3_FILE.exists() else {}
    dataset_fingerprint = hashlib.sha256(DATASET_V3_FILE.read_bytes()).hexdigest()
    same_metric_scope = previous_status.get("dataset_fingerprint") == dataset_fingerprint
''')
s=s.replace('    best = previous_status.get("best") or {"quality": -1.0, "round": 0}\n    start_round = max([int(r.get("round", 0)) for r in previous_rounds] or [0]) + 1 if resume_adapter else 1', '    best = (previous_status.get("best") if same_metric_scope else None) or {"quality": -1.0, "round": 0, "dataset_fingerprint": dataset_fingerprint}\n    best["dataset_fingerprint"] = dataset_fingerprint\n    start_round = max([int(r.get("round", 0)) for r in previous_rounds] or [0]) + 1 if resume_adapter else 1')
s=s.replace('        keep = quality >= best["quality"] - REGRESSION_TOLERANCE', '        keep = quality >= before["quality"] - REGRESSION_TOLERANCE and quality >= best["quality"] - REGRESSION_TOLERANCE')
s=s.replace('        record = {\n            "type": "round_v3",', '        record = {\n            "type": "round_v3",\n            "dataset_fingerprint": dataset_fingerprint,')
s=s.replace('    write_json(STATUS_V3_FILE, {"state": "running", "round": round_idx,', '    write_json(STATUS_V3_FILE, {"dataset_fingerprint": dataset_fingerprint, "state": "running", "round": round_idx,')
s=s.replace('    write_json(STATUS_V3_FILE, {"state": "completed", "message": "v3 self-iterating loop completed",', '    write_json(STATUS_V3_FILE, {"dataset_fingerprint": dataset_fingerprint, "state": "completed", "message": "v3 self-iterating loop completed",')
p.write_text(s,encoding='utf-8')
