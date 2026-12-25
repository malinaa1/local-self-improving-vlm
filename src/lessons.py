from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from config import ROUNDS_V2_FILE, RUNS_DIR

LESSONS_FILE = RUNS_DIR / "lessons_v2.jsonl"
LESSONS_MD = RUNS_DIR / "lessons.md"


def _delta(current: dict, previous: dict | None, key: str) -> float:
    if not previous:
        return 0.0
    return float(current.get(key, 0.0)) - float(previous.get(key, 0.0))


def summarize_round(record: dict, previous: dict | None = None) -> dict:
    keys = {
        "visual_exact": record.get("after_visual_exact", 0.0),
        "text_exact": record.get("after_text_exact", 0.0),
        "quality": record.get("after_quality", 0.0),
        "grounding": record.get("after_visual_dependence", 0.0),
        "hallucination_fp": record.get("after_hallucination_fp", 0.0),
    }
    deltas = {
        "visual_exact": _delta(keys, previous, "visual_exact"),
        "text_exact": _delta(keys, previous, "text_exact"),
        "quality": _delta(keys, previous, "quality"),
        "grounding": _delta(keys, previous, "grounding"),
        "hallucination_fp": _delta(keys, previous, "hallucination_fp"),
    }
    lessons = []
    if deltas["visual_exact"] >= 0.05:
        lessons.append("规则可验证标签和困难样本加权能在短轮次内提升视觉问答准确率。")
    if keys["grounding"] < 0.20:
        lessons.append("准确率提升不等于视觉依赖增强；下一轮应加入模糊/缺失视觉证据的反事实训练。")
    if keys["text_exact"] - keys["visual_exact"] > 0.10:
        lessons.append("文本镜像表现高于视觉输入，说明存在语言捷径；应优先训练视觉桥接样本。")
    if keys["hallucination_fp"] > 0.05:
        lessons.append("无目标负样本的误报偏高；应提高不存在物体和不可见证据样本的权重。")
    if deltas["quality"] < -0.03:
        lessons.append("综合质量回退，下一轮降低学习率或缩小训练样本覆盖范围。")
    if not lessons:
        lessons.append("本轮指标稳定，继续保留当前课程并扩大留出组合。")
    out = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "round": record.get("round"),
        "metrics": keys,
        "deltas": deltas,
        "lessons": lessons,
        "action": "upweight_visual_intervention" if keys["grounding"] < 0.20 else "continue_curriculum",
    }
    with LESSONS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(out, ensure_ascii=False) + "\n")
    write_markdown()
    return out


def write_markdown() -> None:
    rows = []
    if LESSONS_FILE.exists():
        for line in LESSONS_FILE.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    lines = ["# 训练经验与下一轮策略", ""]
    for row in rows[-30:]:
        lines.append(f"## 第 {row['round']} 轮")
        lines.append(f"- 质量：{row['metrics']['quality']:.3f}，视觉精确：{row['metrics']['visual_exact']:.3f}，视觉依赖：{row['metrics']['grounding']:.3f}")
        for lesson in row["lessons"]:
            lines.append(f"- {lesson}")
        lines.append(f"- 下一步：`{row['action']}`")
        lines.append("")
    LESSONS_MD.write_text("\n".join(lines), encoding="utf-8")


def load_action_weights() -> dict[str, float]:
    weights: dict[str, float] = {}
    if not LESSONS_FILE.exists():
        return weights
    rows = [json.loads(line) for line in LESSONS_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows[-8:]:
        if row.get("action") == "upweight_visual_intervention":
            weights["visual_intervention"] = weights.get("visual_intervention", 0.0) + 0.5
    return weights
