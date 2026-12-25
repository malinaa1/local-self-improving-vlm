from pathlib import Path
p = Path("src/data_gen_v3.py")
s = p.read_text(encoding="utf-8")
s = s.replace(
    'def base_row(name: str, image: Image.Image, question: str, answer: str, capability: str, text_context: str, difficulty: int, rule_id: str) -> dict:\n    key = name\n',
    'def base_row(name: str, image: Image.Image, question: str, answer: str, capability: str, text_context: str, difficulty: int, rule_id: str) -> dict:\n    key = name\n    question = question.strip()\n    if "briefly with only" not in question.lower():\n        question += " Answer briefly with only the exact answer."\n',
)
s = s.replace(
    '    rows = synthetic_rows(args.synthetic, seed=20261224) + external_rows()\n',
    '    rows = synthetic_rows(args.synthetic, seed=20261224) + external_rows()\n    for row in rows:\n        q = row["question"].strip()\n        if "briefly with only" not in q.lower():\n            q += " Answer briefly with only the exact answer."\n            row["question"] = q\n            row["text_question"] = row["text_question"].strip() + " Answer briefly with only the exact answer."\n        if row.get("source") == "capability_benchmark":\n            family, idx = row["id"].split("_")[:2]\n            bucket = int(idx) % 20\n            row["split"] = "train" if bucket < 14 else ("val" if bucket < 17 else "test")\n',
)
p.write_text(s, encoding="utf-8")
