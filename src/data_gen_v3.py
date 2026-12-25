from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "dataset_v3.jsonl"
V2 = ROOT / "data" / "dataset_v2.jsonl"
IMG_DIR = ROOT / "data" / "v3_images"
FONT = "C:/Windows/Fonts/arial.ttf"
MONO = "C:/Windows/Fonts/consola.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def split_for(key: str) -> str:
    h = sum(ord(c) for c in key) % 100
    return "train" if h < 70 else ("val" if h < 85 else "test")


def save_image(image: Image.Image, name: str) -> str:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    path = IMG_DIR / f"{name}.png"
    image.save(path)
    return str(path.relative_to(ROOT)).replace("\\", "/")


def base_row(name: str, image: Image.Image, question: str, answer: str, capability: str, text_context: str, difficulty: int, rule_id: str) -> dict:
    key = name
    question = question.strip()
    if "briefly with only" not in question.lower():
        question += " Answer briefly with only the exact answer."
    return {
        "id": name,
        "split": split_for(key),
        "image": save_image(image, name),
        "question": question,
        "answer": str(answer),
        "text_question": f"Based on this description: {text_context} {question}",
        "text_answer": str(answer),
        "text_context": text_context,
        "source": "capability_benchmark",
        "license": "generated-by-project",
        "capability": capability,
        "rule_id": rule_id,
        "difficulty": difficulty,
        "visual_bridge_eligible": True,
    }


def text_card(idx: int, rng: random.Random) -> list[dict]:
    title = rng.choice(["Project Notes", "Reading Check", "System Status", "Field Report"])
    subject = rng.choice(["Ada", "Ben", "Chen", "Dana"])
    count = rng.randint(2, 6)
    color = rng.choice(["red", "blue", "green", "yellow"])
    line2 = f"{subject} has {count} {color} markers."
    image = Image.new("RGB", (512, 256), "white")
    d = ImageDraw.Draw(image)
    d.rectangle((18, 18, 494, 72), fill=(32, 72, 128))
    d.text((34, 30), title, fill="white", font=font(FONT, 26))
    d.text((34, 96), line2, fill=(25, 25, 25), font=font(FONT, 21))
    d.text((34, 136), "The report is ready for review.", fill=(60, 60, 60), font=font(FONT, 18))
    d.text((34, 188), "Status: OK", fill=(35, 120, 65), font=font(FONT, 18))
    context = f"The card is titled {title!r}. It says {line2} It also says the report is ready for review and status is OK."
    rows = [
        base_row(f"text_{idx:04d}_title", image, "What is the title shown on the card?", title, "reading", context, 1, "document_title"),
        base_row(f"text_{idx:04d}_count", image, f"How many {color} markers does {subject} have?", str(count), "reading", context, 2, "document_fact_count"),
        base_row(f"text_{idx:04d}_status", image, "What status is shown on the card?", "ok", "reading", context, 1, "document_status"),
    ]
    return rows


def code_card(idx: int, rng: random.Random) -> list[dict]:
    a, b = rng.randint(2, 9), rng.randint(2, 9)
    fn = rng.choice(["add", "total", "combine", "sum_values"])
    code = [f"def {fn}(a, b):", "    return a + b", "", f"x = {fn}({a}, {b})", "print(x)"]
    image = Image.new("RGB", (560, 330), (248, 250, 252))
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 560, 46), fill=(36, 41, 46))
    d.text((18, 12), "Python", fill=(255, 255, 255), font=font(FONT, 20))
    for i, line in enumerate(code):
        d.text((22, 72 + i * 38), line, fill=(28, 38, 48), font=font(MONO, 21))
    context = f"The image shows Python code defining function {fn}, assigning x = {fn}({a}, {b}), and printing x."
    return [
        base_row(f"code_{idx:04d}_lang", image, "What programming language is this code written in?", "python", "code", context, 1, "code_language"),
        base_row(f"code_{idx:04d}_fn", image, "What is the function name?", fn, "code", context, 2, "code_function_name"),
        base_row(f"code_{idx:04d}_output", image, "What value is printed?", str(a + b), "code", context, 3, "code_execution"),
    ]


def chart_card(idx: int, rng: random.Random) -> list[dict]:
    labels = ["A", "B", "C", "D"]
    values = [rng.randint(3, 12) for _ in labels]
    image = Image.new("RGB", (560, 340), "white")
    d = ImageDraw.Draw(image)
    d.text((22, 16), "Quarterly Values", fill=(25, 25, 25), font=font(FONT, 22))
    baseline = 292
    for i, (label, value) in enumerate(zip(labels, values)):
        x = 78 + i * 116
        height = value * 18
        d.rectangle((x, baseline - height, x + 68, baseline), fill=(62, 118, 196))
        d.text((x + 22, baseline + 12), label, fill=(25, 25, 25), font=font(FONT, 18))
        d.text((x + 24, baseline - height - 26), str(value), fill=(25, 25, 25), font=font(FONT, 16))
    d.line((52, baseline, 520, baseline), fill=(35, 35, 35), width=2)
    high = labels[values.index(max(values))]
    low = labels[values.index(min(values))]
    context = f"The bar chart has bars labeled A, B, C, D with values {dict(zip(labels, values))}."
    return [
        base_row(f"chart_{idx:04d}_high", image, "Which bar has the highest value?", high, "chart", context, 2, "chart_max"),
        base_row(f"chart_{idx:04d}_low", image, "Which bar has the lowest value?", low, "chart", context, 2, "chart_min"),
        base_row(f"chart_{idx:04d}_value", image, f"What is the value of bar {labels[0]}?", str(values[0]), "chart", context, 2, "chart_value"),
    ]


def comprehension_card(idx: int, rng: random.Random) -> list[dict]:
    name = rng.choice(["Mina", "Leo", "Nora", "Omar"])
    books = rng.randint(2, 5)
    coins = rng.randint(2, 5)
    image = Image.new("RGB", (560, 300), (252, 248, 238))
    d = ImageDraw.Draw(image)
    d.text((26, 22), "Mini Story", fill=(88, 55, 22), font=font(FONT, 26))
    d.text((26, 78), f"{name} keeps {books} books and {coins} coins.", fill=(35, 35, 35), font=font(FONT, 21))
    d.text((26, 124), "All items are on the same shelf.", fill=(75, 75, 75), font=font(FONT, 19))
    d.text((26, 198), f"Question: How many items are there?", fill=(35, 35, 35), font=font(FONT, 19))
    context = f"The story says {name} keeps {books} books and {coins} coins, all on the same shelf."
    return [
        base_row(f"comp_{idx:04d}_total", image, "How many items are there?", str(books + coins), "comprehension", context, 3, "story_total"),
        base_row(f"comp_{idx:04d}_books", image, "How many books are there?", str(books), "comprehension", context, 2, "story_fact"),
        base_row(f"comp_{idx:04d}_name", image, "Who keeps the items?", name.lower(), "comprehension", context, 1, "story_name"),
    ]


def include_twemoji() -> list[dict]:
    if not V2.exists():
        return []
    rows = []
    for line in V2.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("source") == "twemoji":
            row = {**row, "id": f"v3_{row['id']}", "capability": "image_recognition", "source": "twemoji"}
            rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    rng = random.Random(20261224)
    rows = include_twemoji()
    for i in range(args.rounds):
        rows.extend(text_card(i, rng))
        rows.extend(code_card(i, rng))
        rows.extend(chart_card(i, rng))
        rows.extend(comprehension_card(i, rng))
    for row in rows:
        q = row["question"].strip()
        if "briefly with only" not in q.lower():
            q += " Answer briefly with only the exact answer."
            row["question"] = q
            row["text_question"] = row["text_question"].strip() + " Answer briefly with only the exact answer."
        if row.get("source") == "capability_benchmark":
            _, idx = row["id"].split("_")[:2]
            bucket = int(idx) % 20
            row["split"] = "train" if bucket < 14 else ("val" if bucket < 17 else "test")
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    counts = {}
    for row in rows:
        counts[row["split"]] = counts.get(row["split"], 0) + 1
    caps = {}
    for row in rows:
        caps[row["capability"]] = caps.get(row["capability"], 0) + 1
    print(f"wrote {len(rows)} rows to {OUT}")
    print("split counts:", counts)
    print("capability counts:", caps)


if __name__ == "__main__":
    main()

