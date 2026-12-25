from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from data_gen import generate_one
from config import ROOT

OUT = ROOT / "data" / "dataset_v2.jsonl"
EXTERNAL_MANIFEST = ROOT / "data" / "external" / "twemoji_manifest.jsonl"


def text_context(objects: list[dict]) -> str:
    if not objects:
        return "There are no shapes."
    items = []
    for obj in objects:
        side = "left" if obj["x"] < 160 else "right"
        vertical = "upper" if obj["y"] < 160 else "lower"
        items.append(f"{obj['color']} {obj['shape']} on the {vertical} {side}")
    return "The image contains " + "; ".join(items) + "."


def stable_split(key: str) -> str:
    h = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100
    if h < 70:
        return "train"
    if h < 85:
        return "val"
    return "test"


def synthetic_rows(count: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(count):
        row = generate_one(rng, i, "train_v2" if i < int(count * 0.7) else ("val_v2" if i < int(count * 0.85) else "test_v2"))
        row["split"] = "train" if i < int(count * 0.7) else ("val" if i < int(count * 0.85) else "test")
        row["source"] = "rulezero_synthetic"
        row["license"] = "generated-by-project"
        row["rule_id"] = row["task_type"]
        row["text_context"] = text_context(row["objects"])
        row["text_question"] = f"Based on this description: {row['text_context']} {row['question']}"
        row["text_answer"] = row["answer"]
        row["visual_bridge_eligible"] = True
        rows.append(row)
    return rows


def external_rows() -> list[dict]:
    rows = []
    if not EXTERNAL_MANIFEST.exists():
        return rows
    for line in EXTERNAL_MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        split = stable_split(item["code"])
        name = item["name"]
        base = {
            "source": "twemoji",
            "source_id": item["codepoint"],
            "license": item["license"],
            "license_url": item["license_url"],
            "source_url": item["source_url"],
            "rule_id": "twemoji_visual_recognition",
            "visual_bridge_eligible": True,
            "text_context": f"The image is a Twemoji icon named {name!r}.",
        }
        rows.append({
            **base,
            "id": f"twemoji_{item['code']}_name",
            "split": split,
            "image": item["image"],
            "question": "What emoji is shown? Answer with its Unicode name in lowercase.",
            "answer": name,
            "text_question": f"Based on this description: {base['text_context']} What emoji is shown?",
            "text_answer": name,
            "task_type": "emoji_name",
            "difficulty": 2,
        })
        rows.append({
            **base,
            "id": f"twemoji_{item['code']}_first",
            "split": split,
            "image": item["image"],
            "question": "What is the first word of the emoji's Unicode name?",
            "answer": name.split()[0],
            "text_question": f"Based on this description: {base['text_context']} What is the first word of the emoji's Unicode name?",
            "text_answer": name.split()[0],
            "task_type": "emoji_first_word",
            "difficulty": 1,
        })
        rows.append({
            **base,
            "id": f"twemoji_{item['code']}_category",
            "split": split,
            "image": item["image"],
            "question": "Is this emoji a face? Answer yes or no.",
            "answer": "yes" if item["category"] == "face" else "no",
            "text_question": f"Based on this description: {base['text_context']} Is this emoji a face? Answer yes or no.",
            "text_answer": "yes" if item["category"] == "face" else "no",
            "task_type": "emoji_category",
            "difficulty": 2,
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", type=int, default=192)
    args = parser.parse_args()
    rows = synthetic_rows(args.synthetic, seed=20261224) + external_rows()
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    counts = {}
    for row in rows:
        counts[row["split"]] = counts.get(row["split"], 0) + 1
    print(f"wrote {len(rows)} rows to {OUT}")
    print("split counts:", counts)
    print("source counts:", {s: sum(1 for r in rows if r["source"] == s) for s in sorted({r["source"] for r in rows})})


if __name__ == "__main__":
    main()
