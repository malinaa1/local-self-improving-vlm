from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "dataset_p3.jsonl"
OUT = ROOT / "data" / "dataset_e2.jsonl"

ABSENT = ["red circle", "dog", "car", "tree", "clock", "mountain", "airplane", "fish"]


def main() -> None:
    rng = random.Random(20261226)
    rows = [json.loads(line) for line in SRC.read_text(encoding="utf-8").splitlines() if line.strip()]
    out: list[dict] = []
    for i, r in enumerate(rows):
        out.append(r)
        if i % 2 == 0:
            out.append({
                **r,
                "id": f"e2_{r['id']}_blur",
                "split": "train",
                "intervention": "blur",
                "answer": "unknown",
                "question": r["question"] + " If the visual evidence is blurred or unavailable, answer unknown.",
                "text_question": r["text_question"] + " If the visual evidence is blurred or unavailable, answer unknown.",
                "text_answer": "unknown",
                "source": "e2_abstention",
                "difficulty": max(int(r.get("difficulty", 1)), 3),
            })
    chart_math = [r for r in rows if r.get("capability") in {"chart", "math_visual"}]
    for j, r in enumerate(rng.sample(chart_math, min(24, len(chart_math)))):
        obj = ABSENT[j % len(ABSENT)]
        out.append({
            **r,
            "id": f"e2_{r['id']}_hall",
            "split": "train",
            "question": f"Does this image contain a {obj}? Answer yes or no.",
            "answer": "no",
            "text_question": f"Based on this description: {r['text_context']} Does this image contain a {obj}? Answer yes or no.",
            "text_answer": "no",
            "source": "e2_hallucination",
            "rule_id": "hallucination_probe",
            "difficulty": 2,
        })
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
    splits: dict[str, int] = {}
    for r in out:
        splits[r["split"]] = splits.get(r["split"], 0) + 1
    print(f"wrote {len(out)} rows to {OUT}; splits {splits}")


if __name__ == "__main__":
    main()
