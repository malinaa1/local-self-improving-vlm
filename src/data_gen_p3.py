from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "dataset_p3.jsonl"
IMG_DIR = ROOT / "data" / "p3_images"
FONT = "C:/Windows/Fonts/arial.ttf"
MONO = "C:/Windows/Fonts/consola.ttf"


def f(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def split_for(key: str) -> str:
    h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 100
    return "train" if h < 70 else ("val" if h < 85 else "test")


def row(name: str, image: Image.Image, question: str, answer: object, capability: str, context: str, difficulty: int, rule_id: str) -> dict:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    path = IMG_DIR / f"{name}.png"
    image.save(path)
    question = question.strip()
    if "answer" not in question.lower():
        question += " Answer briefly with only the exact answer."
    return {
        "id": name,
        "split": split_for(name),
        "image": str(path.relative_to(ROOT)).replace("\\", "/"),
        "question": question,
        "answer": str(answer),
        "text_context": context,
        "text_question": f"Based on this description: {context} {question}",
        "text_answer": str(answer),
        "source": "p3_realistic",
        "license": "generated-by-project",
        "capability": capability,
        "rule_id": rule_id,
        "difficulty": difficulty,
        "visual_bridge_eligible": True,
    }


def canvas(w: int, h: int, bg=(255, 255, 255)) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (w, h), bg)
    return image, ImageDraw.Draw(image)


def grouped_bar(idx: int, rng: random.Random) -> list[dict]:
    years = ["2020", "2021", "2022", "2023"]
    cats = ["Revenue", "Cost"]
    values = {y: [rng.randint(20, 90) for _ in cats] for y in years}
    image, d = canvas(760, 460)
    d.text((22, 18), "Annual Financial Summary", fill=(20, 20, 20), font=f(FONT, 24))
    colors = [(58, 118, 196), (214, 98, 72)]
    base = 380
    left, right = 80, 720
    for y_i, year in enumerate(years):
        for c_i in range(2):
            x = left + y_i * 90 + c_i * 34
            v = values[year][c_i]
            h = v * 2.4
            d.rectangle((x, base - h, x + 28, base), fill=colors[c_i])
            d.text((x + 4, base - h - 22), str(v), fill=(30, 30, 30), font=f(FONT, 15))
        d.text((left + y_i * 90 + 12, base + 12), year, fill=(30, 30, 30), font=f(FONT, 17))
    d.line((left - 12, base, right + 8, base), fill=(40, 40, 40), width=2)
    d.rectangle((560, 60, 596, 74), fill=colors[0]); d.text((602, 58), "Revenue", fill=(30, 30, 30), font=f(FONT, 15))
    d.rectangle((560, 86, 596, 100), fill=colors[1]); d.text((602, 84), "Cost", fill=(30, 30, 30), font=f(FONT, 15))
    ctx = f"The grouped bar chart shows Revenue and Cost for years 2020-2023 with values: " + "; ".join(f"{y}: Revenue {values[y][0]}, Cost {values[y][1]}" for y in years) + "."
    rows = []
    qy = rng.choice(years)
    rows.append(row(f"p3_bar_{idx:03d}_value", image, f"What is the Revenue in {qy}?", values[qy][0], "chart", ctx, 2, "bar_read_value"))
    totals = {y: sum(v) for y, v in values.items()}
    hi = max(totals, key=totals.get)
    rows.append(row(f"p3_bar_{idx:03d}_maxyear", image, "Which year has the highest total of Revenue plus Cost?", hi, "chart", ctx, 3, "bar_total_max"))
    dy = rng.choice(years)
    rows.append(row(f"p3_bar_{idx:03d}_diff", image, f"In {dy}, what is Revenue minus Cost?", values[dy][0] - values[dy][1], "chart", ctx, 3, "bar_diff"))
    return rows


def line_chart(idx: int, rng: random.Random) -> list[dict]:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    series_a = [rng.randint(10, 80) for _ in months]
    series_b = [rng.randint(10, 80) for _ in months]
    image, d = canvas(760, 460)
    d.text((22, 18), "Monthly Sales Trend", fill=(20, 20, 20), font=f(FONT, 24))
    left, right, top, base = 90, 720, 70, 390
    x_step = (right - left) / (len(months) - 1)
    def xy(vals):
        return [(left + i * x_step, base - v * 3.4) for i, v in enumerate(vals)]
    for y in range(0, 101, 20):
        yy = base - y * 3.4
        d.line((left, yy, right, yy), fill=(225, 225, 225), width=1)
        d.text((left - 34, yy - 8), str(y), fill=(120, 120, 120), font=f(FONT, 13))
    d.line((left, base, right, base), fill=(40, 40, 40), width=2)
    for i, m in enumerate(months):
        d.text((left + i * x_step - 8, base + 10), m, fill=(30, 30, 30), font=f(FONT, 15))
    d.line(xy(series_a), fill=(50, 110, 190), width=4)
    d.line(xy(series_b), fill=(210, 90, 60), width=4)
    for x, y in xy(series_a): d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(50, 110, 190))
    for x, y in xy(series_b): d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(210, 90, 60))
    d.rectangle((570, 60, 606, 74), fill=(50, 110, 190)); d.text((612, 58), "Product A", fill=(30, 30, 30), font=f(FONT, 15))
    d.rectangle((570, 86, 606, 100), fill=(210, 90, 60)); d.text((612, 84), "Product B", fill=(30, 30, 30), font=f(FONT, 15))
    ctx = f"The line chart shows monthly sales for Product A ({series_a}) and Product B ({series_b}) from Jan to Jun."
    rows = []
    qi = rng.randrange(len(months))
    rows.append(row(f"p3_line_{idx:03d}_value", image, f"What is the value of Product A in {months[qi]}?", series_a[qi], "chart", ctx, 2, "line_read_value"))
    ma = months[series_a.index(max(series_a))]
    rows.append(row(f"p3_line_{idx:03d}_max", image, "In which month is Product A highest?", ma, "chart", ctx, 3, "line_max_month"))
    qm = rng.choice(months)
    above = series_a[months.index(qm)] > series_b[months.index(qm)]
    rows.append(row(f"p3_line_{idx:03d}_compare", image, f"In {qm}, is Product A above Product B?", "above" if above else "below", "chart", ctx, 3, "line_compare"))
    return rows


def pie_chart(idx: int, rng: random.Random) -> list[dict]:
    cats = ["Apples", "Bananas", "Cherries", "Dates", "Figs"]
    k = rng.randint(3, 5)
    cats = cats[:k]
    values = [rng.randint(10, 60) for _ in cats]
    total = sum(values)
    image, d = canvas(720, 460)
    d.text((22, 18), "Fruit Market Share", fill=(20, 20, 20), font=f(FONT, 24))
    colors = [(66, 133, 244), (251, 188, 4), (234, 67, 53), (52, 168, 83), (171, 71, 188)]
    box = (80, 70, 360, 350)
    start = 0
    for c_i, v in enumerate(values):
        sweep = 360 * v / total
        d.pieslice(box, start, start + sweep, fill=colors[c_i], outline=(255, 255, 255), width=2)
        mid = math.radians(start + sweep / 2)
        lx = 220 + math.cos(mid) * 100
        ly = 210 + math.sin(mid) * 100
        d.text((lx - 12, ly - 10), str(v), fill=(255, 255, 255), font=f(FONT, 16))
        start += sweep
    y = 72
    for c_i, (cat, v) in enumerate(zip(cats, values)):
        d.rectangle((430, y, 462, y + 12), fill=colors[c_i])
        d.text((470, y - 2), f"{cat}: {v}", fill=(30, 30, 30), font=f(FONT, 16))
        y += 34
    ctx = f"The pie chart shows fruit counts: " + ", ".join(f"{c} {v}" for c, v in zip(cats, values)) + f". Total is {total}."
    rows = []
    largest = cats[values.index(max(values))]
    rows.append(row(f"p3_pie_{idx:03d}_max", image, "Which fruit has the largest slice?", largest, "chart", ctx, 2, "pie_max"))
    qc = rng.choice(cats)
    rows.append(row(f"p3_pie_{idx:03d}_count", image, f"How many units does {qc} have?", values[cats.index(qc)], "chart", ctx, 2, "pie_count"))
    rows.append(row(f"p3_pie_{idx:03d}_total", image, "What is the total number of fruit units?", total, "chart", ctx, 3, "pie_total"))
    return rows


def function_graph(idx: int, rng: random.Random) -> list[dict]:
    a = rng.choice([-3, -2, -1, 1, 2, 3])
    b = rng.choice([-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6])
    image, d = canvas(720, 460)
    d.text((22, 18), f"y = {a}x + {b}", fill=(20, 20, 20), font=f(FONT, 24))
    left, right, top, base = 80, 680, 70, 380
    cx, cy = (left + right) // 2, (top + base) // 2
    d.line((left, cy, right, cy), fill=(40, 40, 40), width=2)
    d.line((cx, top, cx, base), fill=(40, 40, 40), width=2)
    for gx in range(-4, 5):
        px = cx + gx * 70
        d.line((px, cy - 4, px, cy + 4), fill=(40, 40, 40), width=2)
        if gx != 0:
            d.text((px - 6, cy + 8), str(gx), fill=(80, 80, 80), font=f(FONT, 13))
    for gy in range(-2, 3):
        py = cy - gy * 50
        d.line((cx - 4, py, cx + 4, py), fill=(40, 40, 40), width=2)
        if gy != 0:
            d.text((cx + 8, py - 8), str(gy), fill=(80, 80, 80), font=f(FONT, 13))
    pts = []
    for gx in range(-4, 5):
        gy = a * gx + b
        pts.append((cx + gx * 70, cy - gy * 50))
    d.line(pts, fill=(55, 115, 210), width=5)
    ctx = f"The graph shows the line y = {a}x + {b} on a coordinate grid where the x-axis runs from -4 to 4."
    rows = []
    qx = rng.randint(-3, 3)
    rows.append(row(f"p3_fn_{idx:03d}_value", image, f"What is y when x is {qx}?", a * qx + b, "math_visual", ctx, 3, "function_value"))
    rows.append(row(f"p3_fn_{idx:03d}_slope", image, "What is the slope of the line?", a, "math_visual", ctx, 3, "function_slope"))
    rows.append(row(f"p3_fn_{idx:03d}_intercept", image, "What is the y-intercept of the line?", b, "math_visual", ctx, 3, "function_intercept"))
    return rows


def geometry(idx: int, rng: random.Random) -> list[dict]:
    shape = rng.choice(["triangle", "rectangle", "trapezoid"])
    image, d = canvas(720, 460)
    d.text((22, 18), "Geometry Problem", fill=(20, 20, 20), font=f(FONT, 24))
    if shape == "triangle":
        base = rng.randint(6, 16) * 2
        height = rng.randint(5, 14)
        d.polygon([(90, 360), (90 + base * 18, 360), (180, 360 - height * 18)], outline=(30, 30, 30), fill=(170, 205, 245), width=4)
        d.text((160, 375), f"base = {base}", fill=(25, 25, 25), font=f(FONT, 18))
        d.text((195, 360 - height * 18 - 28), f"height = {height}", fill=(25, 25, 25), font=f(FONT, 18))
        ctx = f"The image shows a triangle with base {base} and height {height}."
        return [
            row(f"p3_geo_{idx:03d}_area", image, "What is the area of the triangle?", base * height // 2, "math_visual", ctx, 3, "triangle_area"),
            row(f"p3_geo_{idx:03d}_base", image, "What is the length of the base?", base, "math_visual", ctx, 2, "triangle_base"),
        ]
    if shape == "rectangle":
        w = rng.randint(5, 18)
        h = rng.randint(4, 15)
        d.rectangle((90, 160, 90 + w * 24, 160 + h * 24), outline=(30, 30, 30), fill=(200, 230, 200), width=4)
        d.text((90 + w * 12 - 12, 395), f"width = {w}", fill=(25, 25, 25), font=f(FONT, 18))
        d.text((90 + w * 24 + 14, 160 + h * 12 - 8), f"height = {h}", fill=(25, 25, 25), font=f(FONT, 18))
        ctx = f"The image shows a rectangle with width {w} and height {h}."
        return [
            row(f"p3_geo_{idx:03d}_area", image, "What is the area of the rectangle?", w * h, "math_visual", ctx, 3, "rect_area"),
            row(f"p3_geo_{idx:03d}_perimeter", image, "What is the perimeter of the rectangle?", 2 * (w + h), "math_visual", ctx, 3, "rect_perimeter"),
        ]
    b1 = rng.randint(6, 14)
    b2 = rng.randint(6, 14)
    h = rng.randint(4, 12)
    d.polygon([(90, 360), (90 + b1 * 20, 360), (90 + (b1 + b2) * 20 // 2, 360 - h * 18), (90 + b2 * 20, 360 - h * 18)], outline=(30, 30, 30), fill=(240, 215, 170), width=4)
    d.text((110, 375), f"top = {b2}", fill=(25, 25, 25), font=f(FONT, 17))
    d.text((120, 330), f"bottom = {b1}", fill=(25, 25, 25), font=f(FONT, 17))
    d.text((400, 360 - h * 18 - 24), f"height = {h}", fill=(25, 25, 25), font=f(FONT, 17))
    ctx = f"The image shows a trapezoid with top base {b2}, bottom base {b1}, and height {h}."
    return [
        row(f"p3_geo_{idx:03d}_area", image, "What is the area of the trapezoid?", (b1 + b2) * h // 2, "math_visual", ctx, 4, "trapezoid_area"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=20)
    args = parser.parse_args()
    rng = random.Random(20261226)
    rows: list[dict] = []
    for i in range(args.rounds):
        rows.extend(grouped_bar(i, rng))
        rows.extend(line_chart(i, rng))
        rows.extend(pie_chart(i, rng))
        rows.extend(function_graph(i, rng))
        rows.extend(geometry(i, rng))
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    caps: dict[str, int] = {}
    splits: dict[str, int] = {}
    for r in rows:
        caps[r["capability"]] = caps.get(r["capability"], 0) + 1
        splits[r["split"]] = splits.get(r["split"], 0) + 1
    print(f"wrote {len(rows)} rows to {OUT}")
    print("capability counts:", caps)
    print("split counts:", splits)


if __name__ == "__main__":
    main()
