from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from config import LESSONS_V3_FILE, RUNS_DIR

LESSONS_MD = Path(os.getenv("LESSONS_MD", str(RUNS_DIR / "lessons_v3.md")))
CAPABILITIES = ["image_recognition", "reading", "code", "chart", "comprehension"]


def summarize_round(record: dict, previous: dict | None = None) -> dict:
    caps = record.get("after_capability_metrics", {}) or {}
    lessons = []
    weak = []
    for cap, m in sorted(caps.items()):
        visual = float(m.get("visual_semantic", m.get("visual_exact", 0.0)))
        grounding = float(m.get("visual_dependence", 0.0))
        if visual < 0.65:
            weak.append(cap)
            lessons.append(f"{cap} 视觉准确率仅 {visual:.2f}，下一轮需要提高该能力样本和变体权重。")
        if grounding < 0.20:
            weak.append(f"{cap}:visual_intervention")
            lessons.append(f"{cap} 在模糊图像干预下几乎不变化，需加强视觉证据依赖训练。")
    if not lessons:
        lessons.append("各能力维度整体稳定，可逐步扩大跨能力组合样本。")
    quality = float(record.get("after_quality", 0.0))
    before_quality = float(record.get("before_quality", 0.0))
    if quality - before_quality >= 0.05:
        lessons.append("本轮课程与 LoRA+ 参数组产生正增益，保留当前学习率配置。")
    elif quality < before_quality - 0.03:
        lessons.append("综合指标回退，建议降低学习率或回滚 checkpoint。")
    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "round": record.get("round"),
        "quality": quality,
        "delta_quality": quality - before_quality,
        "capability_metrics": caps,
        "weak": sorted(set(weak)),
        "lessons": lessons,
        "actions": ["upweight:" + x for x in sorted(set(weak))],
    }
    with LESSONS_V3_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_markdown()
    return row


def load_action_weights() -> dict[str, float]:
    weights = {"capability": {}, "visual_intervention": {}}
    if not LESSONS_V3_FILE.exists():
        return weights
    rows = [json.loads(line) for line in LESSONS_V3_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows[-10:]:
        for action in row.get("actions", []):
            if not action.startswith("upweight:"):
                continue
            target = action.split(":", 1)[1]
            if ":" in target:
                cap, kind = target.split(":", 1)
                weights[kind][cap] = weights[kind].get(cap, 0.0) + 0.75
            else:
                weights["capability"][target] = weights["capability"].get(target, 0.0) + 0.75
    return weights


def write_markdown() -> None:
    rows = []
    if LESSONS_V3_FILE.exists():
        rows = [json.loads(line) for line in LESSONS_V3_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    lines = ["# v3 训练经验与课程策略", ""]
    for row in rows[-30:]:
        lines.append(f"## 第 {row['round']} 轮")
        lines.append(f"- 质量：{row['quality']:.3f}，较上一轮 {row['delta_quality']:+.3f}")
        for cap, m in row.get("capability_metrics", {}).items():
            lines.append(f"- {cap}: visual={m.get('visual_exact', 0):.3f}, text={m.get('text_exact', 0):.3f}, grounding={m.get('visual_dependence', 0):.3f}")
        for lesson in row.get("lessons", []):
            lines.append(f"- {lesson}")
        if row.get("actions"):
            lines.append("- 课程动作：" + ", ".join(row["actions"]))
        lines.append("")
    LESSONS_MD.write_text("\n".join(lines), encoding="utf-8")

