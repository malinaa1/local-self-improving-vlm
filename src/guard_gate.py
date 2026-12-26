from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from guard_core import eval_code_row
from run_top_benchmarks import BENCH, exact_any, generate_vqa, image_from_value, numeric_score


class FastGuard:
    """Small held-out real probes evaluated in-process during training rounds."""

    def __init__(self, probes_file: Path, n: int = 3):
        probes = json.loads(probes_file.read_text(encoding="utf-8"))
        self.indices = {k: self.balanced(v, n) for k, v in probes.items()}
        self.mv = pd.read_parquet(BENCH / "mathvista" / "testmini.parquet") if "mathvista" in self.indices else None
        self.cq = pd.read_parquet(BENCH / "chartqa" / "test.parquet") if "chartqa" in self.indices else None
        self.he = pd.read_parquet(BENCH / "code" / "humaneval.parquet") if "humaneval" in self.indices else None

    @staticmethod
    def balanced(indices: list[int], n: int) -> list[int]:
        if len(indices) <= n:
            return indices
        pos_n = (n + 1) // 2
        neg_n = n - pos_n
        return indices[:pos_n] + indices[-neg_n:]

    def score(self, model, processor) -> dict:
        items: dict[str, dict] = {}
        for i in self.indices.get("mathvista", []):
            r = self.mv.iloc[i]
            pred = generate_vqa(model, processor, r, str(r["query"]), image_from_value(r.get("decoded_image")), max_new_tokens=24)
            items[f"mathvista_{i}"] = {"score": numeric_score(pred, str(r["answer"])), "prediction": pred}
        for i in self.indices.get("chartqa", []):
            r = self.cq.iloc[i]
            pred = generate_vqa(model, processor, r, str(r["query"]) + " Answer briefly with only the answer.", image_from_value(r.get("image")), max_new_tokens=24)
            labels = list(r["label"]) if hasattr(r["label"], "__iter__") and not isinstance(r["label"], str) else [r["label"]]
            items[f"chartqa_{i}"] = {"score": exact_any(pred, labels), "prediction": pred}
        for i in self.indices.get("humaneval", []):
            items[f"humaneval_{i}"] = eval_code_row(model, processor, self.he.iloc[i])
        by_kind: dict[str, list[float]] = {}
        for key, val in items.items():
            kind = key.split("_")[0]
            by_kind.setdefault(kind, []).append(float(val["score"]))
        kinds = {k: sum(v) / len(v) for k, v in by_kind.items()}
        total = sum(float(v["score"]) for v in items.values()) / max(1, len(items))
        return {"by_kind": kinds, "total": total}
