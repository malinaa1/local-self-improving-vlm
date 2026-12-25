from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "dataset_stage1.jsonl"
IMG_DIR = ROOT / "data" / "stage1_images"
FONT = "C:/Windows/Fonts/arial.ttf"
MONO = "C:/Windows/Fonts/consola.ttf"


def f(path: str, size: int):
    return ImageFont.truetype(path, size)


def split_for(key: str) -> str:
    h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 100
    return "train" if h < 70 else ("val" if h < 85 else "test")


def row(name: str, image: Image.Image, question: str, answer: str, capability: str, context: str, difficulty: int, rule_id: str) -> dict:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    path = IMG_DIR / f"{name}.png"
    image.save(path)
    question = question.strip()
    if "briefly with only" not in question.lower():
        question += " Answer briefly with only the exact answer."
    return {
        "id": name, "split": split_for(name), "image": str(path.relative_to(ROOT)).replace("\\", "/"),
        "question": question, "answer": str(answer), "text_context": context,
        "text_question": f"Based on this description: {context} {question}",
        "text_answer": str(answer), "source": "stage1_targeted", "license": "generated-by-project",
        "capability": capability, "rule_id": rule_id, "difficulty": difficulty, "visual_bridge_eligible": True,
    }


def math_line(idx: int, rng: random.Random) -> list[dict]:
    a = rng.choice([-3, -2, -1, 1, 2, 3])
    b = rng.randint(-5, 5)
    image = Image.new("RGB", (520, 360), "white")
    d = ImageDraw.Draw(image)
    d.line((60, 300, 480, 300), fill=(40, 40, 40), width=3)
    d.line((70, 320, 70, 40), fill=(40, 40, 40), width=3)
    for x in range(1, 6):
        px = 70 + x * 70
        d.line((px, 295, px, 305), fill=(40, 40, 40), width=2)
        d.text((px - 5, 310), str(x), fill=(40, 40, 40), font=f(FONT, 14))
    d.text((18, 16), f"y = {a}x + {b}", fill=(25, 25, 25), font=f(FONT, 22))
    pts = []
    for x in range(0, 6):
        y = a * x + b
        px = 70 + x * 70
        py = 300 - y * 18
        pts.append((px, py))
    d.line(pts, fill=(55, 115, 210), width=5)
    ctx = f"The image shows the line y = {a}x + {b} on a coordinate grid. The x-axis is labeled 1 through 5."
    return [
        row(f"math_line_{idx:04d}_value", image, f"What is y when x is 3?", a * 3 + b, "math_visual", ctx, 3, "linear_function"),
        row(f"math_line_{idx:04d}_slope", image, "What is the slope of the line?", a, "math_visual", ctx, 3, "linear_slope"),
    ]


def math_shape(idx: int, rng: random.Random) -> list[dict]:
    base = rng.randint(4, 12)
    height = rng.randint(4, 12)
    image = Image.new("RGB", (520, 360), (250, 250, 250))
    d = ImageDraw.Draw(image)
    d.polygon([(90, 285), (430, 285), (260, 75)], outline=(35, 35, 35), fill=(170, 205, 245), width=4)
    d.text((225, 300), f"base = {base}", fill=(25, 25, 25), font=f(FONT, 18))
    d.text((285, 155), f"height = {height}", fill=(25, 25, 25), font=f(FONT, 18))
    ctx = f"The image shows a triangle with base {base} and height {height}."
    return [
        row(f"math_shape_{idx:04d}_area", image, "What is the area of the triangle?", base * height / 2, "math_visual", ctx, 3, "triangle_area"),
        row(f"math_shape_{idx:04d}_base", image, "What is the length of the base?", base, "math_visual", ctx, 2, "triangle_base"),
    ]


def chart_hard(idx: int, rng: random.Random) -> list[dict]:
    labels = ["A", "B", "C", "D", "E"]
    values = [rng.randint(3, 15) for _ in labels]
    image = Image.new("RGB", (620, 360), "white")
    d = ImageDraw.Draw(image)
    d.text((22, 16), "Quarterly Values", fill=(25, 25, 25), font=f(FONT, 22))
    base = 300
    for i, (label, value) in enumerate(zip(labels, values)):
        x = 75 + i * 100
        h = value * 13
        d.rectangle((x, base - h, x + 52, base), fill=(65, 125, 205))
        d.text((x + 18, base + 12), label, fill=(25, 25, 25), font=f(FONT, 15))
        d.text((x + 18, base - h - 22), str(value), fill=(25, 25, 25), font=f(FONT, 14))
    ctx = f"The bar chart has bars A, B, C, D, E with values {dict(zip(labels, values))}."
    return [
        row(f"chart_hard_{idx:04d}_sum", image, "What is the sum of all bar values?", sum(values), "chart", ctx, 4, "chart_sum"),
        row(f"chart_hard_{idx:04d}_max", image, "Which bar has the highest value?", labels[values.index(max(values))], "chart", ctx, 3, "chart_max"),
        row(f"chart_hard_{idx:04d}_compare", image, f"Is bar {labels[0]} greater than bar {labels[1]}?", "yes" if values[0] > values[1] else "no", "chart", ctx, 4, "chart_compare"),
    ]


def code_card(idx: int, rng: random.Random) -> list[dict]:
    a, b = rng.randint(2, 12), rng.randint(2, 12)
    fn = rng.choice(["add_values", "multiply_values", "max_of_two", "sum_squares"])
    if fn == "add_values":
        code = [f"def {fn}(a, b):", "    return a + b", "", f"result = {fn}({a}, {b})"]
        ans = a + b
    elif fn == "multiply_values":
        code = [f"def {fn}(a, b):", "    return a * b", "", f"result = {fn}({a}, {b})"]
        ans = a * b
    elif fn == "max_of_two":
        code = [f"def {fn}(a, b):", "    return max(a, b)", "", f"result = {fn}({a}, {b})"]
        ans = max(a, b)
    else:
        code = [f"def {fn}(a, b):", "    return a * a + b * b", "", f"result = {fn}({a}, {b})"]
        ans = a * a + b * b
    image = Image.new("RGB", (620, 320), (248, 250, 252))
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, 620, 44), fill=(35, 41, 47))
    d.text((18, 11), "Python", fill="white", font=f(FONT, 19))
    for i, line in enumerate(code):
        d.text((22, 70 + i * 38), line, fill=(28, 38, 48), font=f(MONO, 20))
    ctx = f"The image shows Python code defining {fn}, then assigning result = {fn}({a}, {b})."
    return [
        row(f"code_stage1_{idx:04d}_result", image, "What value is assigned to result?", ans, "code", ctx, 3, "code_execution"),
        row(f"code_stage1_{idx:04d}_fn", image, "What is the function name?", fn, "code", ctx, 2, "code_function_name"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=45)
    args = parser.parse_args()
    rng = random.Random(20261225)
    rows = []
    for i in range(args.rounds):
        rows.extend(math_line(i, rng))
        rows.extend(math_shape(i, rng))
        rows.extend(chart_hard(i, rng))
        rows.extend(code_card(i, rng))
    # Keep external visual recognition from the current curated set.
    v3 = ROOT / "data" / "dataset_v3.jsonl"
    if v3.exists():
        for line in v3.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("source") == "twemoji":
                rows.append({**r, "id": "stage1_" + r["id"], "source": "twemoji", "license": r.get("license", "CC-BY-4.0")})
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    counts = {}
    caps = {}
    for r in rows:
        counts[r["split"]] = counts.get(r["split"], 0) + 1
        caps[r["capability"]] = caps.get(r["capability"], 0) + 1
    print(f"wrote {len(rows)} rows to {OUT}")
    print("split counts:", counts)
    print("capability counts:", caps)


if __name__ == "__main__":
    main()
