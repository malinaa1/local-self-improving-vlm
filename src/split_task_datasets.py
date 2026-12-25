from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "dataset_p3.jsonl"
OUT_CHART = ROOT / "data" / "dataset_chart.jsonl"
OUT_MATH = ROOT / "data" / "dataset_math.jsonl"


def main() -> None:
    rows = [json.loads(line) for line in SRC.read_text(encoding="utf-8").splitlines() if line.strip()]
    chart = [r for r in rows if r.get("capability") == "chart"]
    math_rows = [r for r in rows if r.get("capability") == "math_visual"]
    OUT_CHART.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in chart) + "\n", encoding="utf-8")
    OUT_MATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in math_rows) + "\n", encoding="utf-8")
    print(f"chart {len(chart)} rows -> {OUT_CHART}")
    print(f"math {len(math_rows)} rows -> {OUT_MATH}")


if __name__ == "__main__":
    main()
