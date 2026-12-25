from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

from config import DATASET_FILE, SEED

COLORS = {
    "red": (220, 60, 60),
    "green": (60, 180, 90),
    "blue": (60, 110, 220),
    "yellow": (235, 205, 70),
    "purple": (155, 85, 200),
    "orange": (240, 145, 60),
}
SHAPES = ["circle", "square", "triangle"]
BG_COLORS = [(245, 245, 245), (235, 245, 255), (255, 248, 225), (240, 255, 240)]


def draw_shape(draw: ImageDraw.ImageDraw, shape: str, xy: tuple[int, int], size: int, color: tuple[int, int, int]) -> None:
    x, y = xy
    box = (x, y, x + size, y + size)
    if shape == "circle":
        draw.ellipse(box, fill=color, outline=(35, 35, 35), width=3)
    elif shape == "square":
        draw.rectangle(box, fill=color, outline=(35, 35, 35), width=3)
    else:
        draw.polygon([(x + size // 2, y), (x, y + size), (x + size, y + size)], fill=color, outline=(35, 35, 35))


def generate_one(rng: random.Random, idx: int, split: str) -> dict:
    w = h = 320
    bg = rng.choice(BG_COLORS)
    image = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(image)

    count = rng.randint(2, 4)
    slots = [(35, 45), (180, 45), (35, 180), (180, 180)]
    rng.shuffle(slots)
    objects = []
    for i in range(count):
        shape = rng.choice(SHAPES)
        color_name, color = rng.choice(list(COLORS.items()))
        x, y = slots[i]
        size = rng.choice([82, 92, 100])
        draw_shape(draw, shape, (x, y), size, color)
        objects.append({"shape": shape, "color": color_name, "x": x, "y": y})

    task_type = rng.choice([
        "color", "count_shape", "leftmost", "background", "has_shape", "count_color"
    ])
    if task_type == "color":
        target = rng.choice(objects)
        question = f"What color is the {target['shape']}?"
        answer = target["color"]
    elif task_type == "count_shape":
        shape = rng.choice(SHAPES)
        question = f"How many {shape} shapes are there?"
        answer = str(sum(1 for obj in objects if obj["shape"] == shape))
    elif task_type == "leftmost":
        leftmost = min(objects, key=lambda obj: obj["x"])
        question = "What shape is on the left side?"
        answer = leftmost["shape"]
    elif task_type == "background":
        question = "What is the dominant background color of the image? Answer with one word."
        nearest = min(
            {"white": (245, 245, 245), "light blue": (235, 245, 255), "cream": (255, 248, 225), "light green": (240, 255, 240)}.items(),
            key=lambda kv: sum((a - b) ** 2 for a, b in zip(kv[1], bg)),
        )[0]
        answer = nearest
    elif task_type == "has_shape":
        shape = rng.choice(SHAPES)
        question = f"Is there at least one {shape}? Answer yes or no."
        answer = "yes" if any(obj["shape"] == shape for obj in objects) else "no"
    else:
        color = rng.choice(list(COLORS))
        question = f"How many {color} shapes are there?"
        answer = str(sum(1 for obj in objects if obj["color"] == color))

    image_path = Path("data") / "images" / f"{split}_{idx:04d}.png"
    image_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(image_path)
    return {
        "id": f"{split}_{idx:04d}",
        "split": split,
        "image": str(image_path).replace("\\", "/"),
        "question": question,
        "answer": answer,
        "task_type": task_type,
        "objects": objects,
        "difficulty": 1 + min(3, count - 2),
    }


def generate_dataset(output: Path, train_count: int, eval_count: int, seed: int = SEED) -> None:
    rng = random.Random(seed)
    rows = []
    for i in range(train_count):
        rows.append(generate_one(rng, i, "train"))
    for i in range(eval_count):
        rows.append(generate_one(rng, i, "eval"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} examples to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=int, default=192)
    parser.add_argument("--eval", type=int, default=64)
    args = parser.parse_args()
    generate_dataset(DATASET_FILE, args.train, args.eval)
