from pathlib import Path
p = Path("src/train_loop_v3.py")
s = p.read_text(encoding="utf-8")
s = s.replace("import argparse\nimport json\n", "import argparse\nimport json\nfrom collections import defaultdict\n")
s = s.replace(
    "def select_training_rows(rows: list[dict], round_idx: int) -> list[dict]:",
    "def balanced_eval_rows(rows: list[dict], limit: int) -> list[dict]:\n    groups = defaultdict(list)\n    for row in rows:\n        groups[row.get(\"capability\") or \"unknown\"].append(row)\n    if not groups:\n        return rows[:limit]\n    per = max(1, limit // len(groups))\n    out = []\n    for cap in sorted(groups):\n        out.extend(groups[cap][:per])\n    i = 0\n    while len(out) < min(limit, len(rows)):\n        cap = sorted(groups)[i % len(groups)]\n        candidates = groups[cap][per:]\n        idx = (i // len(groups)) % max(1, len(candidates))\n        if candidates:\n            out.append(candidates[idx])\n        i += 1\n    return out[:limit]\n\n\ndef select_training_rows(rows: list[dict], round_idx: int) -> list[dict]:",
)
s = s.replace(
    '        if row.get("source") == "twemoji":\n            weight += 0.35\n',
    '        if row.get("source") == "twemoji":\n            weight += 0.35\n        if str(row.get("answer", "")).lower() in {"no", "0", "unknown"}:\n            weight += 1.25\n',
)
s = s.replace(
    '        if pred.get("exact", 0.0) < 0.5 or stable_under_blur:\n            append_jsonl(HARD_V3_FILE, {**pred, "reason": "wrong" if pred.get("exact", 0.0) < 0.5 else "visual_intervention_stable"})',
    '        sem = pred.get("semantic_exact", pred.get("exact", 0.0))\n        if sem < 0.5 or stable_under_blur:\n            append_jsonl(HARD_V3_FILE, {**pred, "reason": "wrong" if sem < 0.5 else "visual_intervention_stable"})',
)
s = s.replace("    eval_rows = val_rows[:EVAL_SAMPLES] or val_rows", "    eval_rows = balanced_eval_rows(val_rows, EVAL_SAMPLES) or val_rows")
s = s.replace('append_log(f"v2 run stopped by control file")', 'append_log(f"v3 run stopped by control file")')
p.write_text(s, encoding="utf-8")
