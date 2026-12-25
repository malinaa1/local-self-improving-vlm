from pathlib import Path
p = Path("src/train_loop_v2.py")
s = p.read_text(encoding="utf-8")
old = '''def save_hard_examples(metrics: dict) -> None:
    for pred in metrics.get("visual_predictions", []):
        if pred.get("exact", 0.0) < 0.5:
            append_jsonl(HARD_V2_FILE, pred)
'''
new = '''def save_hard_examples(metrics: dict) -> None:
    blurred = {p.get("id"): p.get("prediction", "") for p in metrics.get("blurred_predictions", [])}
    for pred in metrics.get("visual_predictions", []):
        stable_under_blur = pred.get("id") in blurred and normalize(pred.get("prediction", "")) == normalize(blurred[pred.get("id")])
        if pred.get("exact", 0.0) < 0.5 or stable_under_blur:
            append_jsonl(HARD_V2_FILE, {**pred, "reason": "wrong" if pred.get("exact", 0.0) < 0.5 else "visual_intervention_stable"})
'''
s = s.replace(old, new)
if 'from scoring import' not in s:
    s = s.replace('from hardware import snapshot', 'from hardware import snapshot\nfrom scoring import normalize')
p.write_text(s, encoding="utf-8")
