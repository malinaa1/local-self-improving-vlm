from pathlib import Path
p = Path("src/train_loop_v2.py")
s = p.read_text(encoding="utf-8")
s = s.replace("import torch\n", "import torch\nfrom PIL import Image, ImageFilter\n")
s = s.replace('    image = Image.open(row["image"]).convert("RGB")\n', '    image = Image.open(row["image"]).convert("RGB")\n    if row.get("intervention") == "blur":\n        image = image.filter(ImageFilter.GaussianBlur(radius=10))\n')
start = s.index("def select_training_rows(")
end = s.index("\ndef train_microbatches(", start)
new_fn = '''def select_training_rows(rows: list[dict], round_idx: int) -> list[dict]:
    train_rows = [r for r in rows if r.get("split") == "train"]
    hard_rows = read_jsonl(HARD_V2_FILE)
    hard_tasks = {r.get("task_type") for r in hard_rows if r.get("task_type")}
    hard_reasons = {r.get("reason") for r in hard_rows}
    weighted = []
    for row in train_rows:
        weight = 1.0 + 0.25 * int(row.get("difficulty", 1))
        if row.get("task_type") in hard_tasks:
            weight += 1.75
        if row.get("source") == "twemoji":
            weight += 0.35
        weighted.extend([row] * max(1, int(weight * 2)))
    rng = random.Random(SEED + round_idx)
    selected = rng.sample(weighted, min(140, len(weighted))) if weighted else train_rows
    if "visual_intervention_stable" in hard_reasons:
        controls = []
        for row in selected:
            if row.get("task_type") in hard_tasks and rng.random() < 0.22:
                controls.append({
                    **row,
                    "id": f"{row.get('id')}_blur_control",
                    "answer": "unknown",
                    "intervention": "blur",
                    "question": row.get("question", "") + " If the visual evidence is blurred or unavailable, answer unknown.",
                })
        selected.extend(controls)
    return selected
'''
s = s[:start] + new_fn + s[end:]
p.write_text(s, encoding="utf-8")
