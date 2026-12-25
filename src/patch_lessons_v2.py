from pathlib import Path
p = Path("src/train_loop_v2.py")
s = p.read_text(encoding="utf-8")
s = s.replace("from eval_v2 import evaluate_v2", "from eval_v2 import evaluate_v2\nfrom lessons import load_action_weights, summarize_round")
s = s.replace("    hard_reasons = {r.get(\"reason\") for r in hard_rows}\n", "    hard_reasons = {r.get(\"reason\") for r in hard_rows}\n    action_weights = load_action_weights()\n")
s = s.replace('        if row.get("source") == "twemoji":\n            weight += 0.35\n', '        if row.get("source") == "twemoji":\n            weight += 0.35\n        if action_weights.get("visual_intervention", 0) > 0 and row.get("source") == "rulezero_synthetic":\n            weight += action_weights["visual_intervention"]\n')
s = s.replace('        append_jsonl(ROUNDS_V2_FILE, record)\n', '        append_jsonl(ROUNDS_V2_FILE, record)\n        summarize_round(record, previous=locals().get("previous_round"))\n        previous_round = record\n')
p.write_text(s, encoding="utf-8")
