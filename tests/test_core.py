from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_gen import generate_one
from scoring import exact_score, normalize, token_f1
import random


def test_generation():
    row = generate_one(random.Random(1), 1, "test")
    assert Path(row["image"]).exists()
    assert row["question"] and row["answer"]
    assert row["split"] == "test"


def test_scoring():
    assert normalize(" Yes! ") == "yes"
    assert exact_score("Yes", "yes") == 1.0
    assert exact_score("blue", "red") == 0.0
    assert token_f1("red circle", "red circle") == 1.0


if __name__ == "__main__":
    test_generation()
    test_scoring()
    print("tests passed")
