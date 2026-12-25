from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v2_dataset():
    path = ROOT / "data" / "dataset_v2.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert rows
    assert {"train", "val", "test"} <= {r["split"] for r in rows}
    assert any(r["source"] == "twemoji" for r in rows)
    assert any(r["source"] == "rulezero_synthetic" for r in rows)
    for row in rows:
        assert Path(ROOT / row["image"]).exists()
        assert row["question"] and row["answer"]
        assert row["text_question"] and row["text_answer"]


if __name__ == "__main__":
    test_v2_dataset()
    print("v2 dataset tests passed")
