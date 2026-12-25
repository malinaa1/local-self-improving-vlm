from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "research_sources.jsonl"
REPORT = ROOT / "docs" / "research.md"

PAPERS = [
    {
        "id": "2612.23921",
        "title": "RuleZero: Rule-First Self-Play for Visual Reasoning",
        "url": "https://arxiv.org/abs/2612.23921",
        "use": "Rule-governed synthetic tasks, code-verified labels, visual/text modality mirrors.",
    },
    {
        "id": "2612.14308",
        "title": "Consensus Is Not Evidence: Rethinking Self-Reward for Test-Time VLM Improvement",
        "url": "https://arxiv.org/abs/2612.14308",
        "use": "Avoid majority-vote self-reward; use semantic support, uncertainty and visual intervention signals.",
    },
    {
        "id": "2611.39061",
        "title": "Do Self-Improving Vision-Language Agents Really Learn to See?",
        "url": "https://arxiv.org/abs/2611.39061",
        "use": "Detect evidence drift with image blur/ablation and visual dependence metrics.",
    },
    {
        "id": "2611.28589",
        "title": "CLOSE: Calibrated Label-free Online Self-Evaluating Verifier",
        "url": "https://arxiv.org/abs/2611.28589",
        "use": "Object hallucination probes and rank-based calibrated verification.",
    },
    {
        "id": "2402.03746",
        "title": "Tuning Large Multimodal Models for Videos using RLAIF",
        "url": "https://arxiv.org/abs/2402.03746",
        "use": "AI-feedback reward model as an auxiliary signal; never replace deterministic labels.",
    },
    {
        "id": "2402.09353",
        "title": "DoRA: Weight-Decomposed Low-Rank Adaptation",
        "url": "https://arxiv.org/abs/2402.09353",
        "use": "Optional stronger adapter parameterization for constrained local training.",
    },
]

REPOS = [
    {
        "full_name": "beita6969/BaseRSI",
        "url": "https://github.com/beita6969/BaseRSI",
        "use": "Recursive self-improvement / harness internalization reference.",
    },
    {
        "full_name": "AMAP-ML/RISE",
        "url": "https://github.com/AMAP-ML/RISE",
        "use": "Reliable improvement in self-evolving VLMs; regression-aware loop.",
    },
    {
        "full_name": "yonseivnl/vlm-rlaif",
        "url": "https://github.com/yonseivnl/vlm-rlaif",
        "use": "Open-source RLAIF implementation reference.",
    },
]

MODELS = [
    {"id": "Qwen/Qwen2-VL-2B-Instruct", "role": "current local baseline", "license": "Apache-2.0"},
    {"id": "Qwen/Qwen2.5-VL-3B-Instruct", "role": "candidate upgrade", "license": "Apache-2.0"},
    {"id": "Qwen/Qwen3-VL-2B-Instruct", "role": "candidate upgrade", "license": "Apache-2.0"},
    {"id": "HuggingFaceTB/SmolVLM2-2.2B-Instruct", "role": "efficient candidate", "license": "Apache-2.0"},
]


def get_json(url: str):
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        return {"error": str(exc)}


def main() -> None:
    rows = []
    for paper in PAPERS:
        api = get_json(f"https://export.arxiv.org/api/query?id_list={paper['id']}")
        entry = api if isinstance(api, dict) and api.get("entry") else {}
        rows.append({"type": "paper", **paper, "published": entry.get("published"), "collected_at": datetime.now(timezone.utc).isoformat()})

    for repo in REPOS:
        api = get_json(f"https://api.github.com/repos/{repo['full_name']}")
        rows.append({
            "type": "repo",
            **repo,
            "stars": api.get("stargazers_count"),
            "license": (api.get("license") or {}).get("spdx_id"),
            "updated_at": api.get("updated_at"),
            "collected_at": datetime.now(timezone.utc).isoformat(),
        })

    for model in MODELS:
        api = get_json(f"https://hf-mirror.com/api/models/{model['id']}")
        rows.append({
            "type": "model",
            **model,
            "downloads": api.get("downloads"),
            "likes": api.get("likes"),
            "pipeline_tag": api.get("pipeline_tag"),
            "collected_at": datetime.now(timezone.utc).isoformat(),
        })

    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

    lines = [
        "# 研究与开源资料",
        "",
        "本项目采用的不是单一论文方法，而是把最新公开研究转化为可验证的本地训练闭环。",
        "",
        "## 研究映射",
        "",
    ]
    for paper in PAPERS:
        lines.append(f"- [{paper['title']}]({paper['url']})：{paper['use']}")
    lines += ["", "## 开源参考", ""]
    for repo in REPOS:
        lines.append(f"- [{repo['full_name']}]({repo['url']})：{repo['use']}")
    lines += ["", "## 候选模型", ""]
    for model in MODELS:
        lines.append(f"- `{model['id']}`：{model['role']}，许可证 `{model['license']}`")
    lines += ["", "## 落地原则", "", "1. 外部资料只做方法参考和公开模型/数据源管理，不把许可证不清晰的数据混入训练。", "2. 视觉任务的训练标签优先由程序规则生成，避免伪标签污染。", "3. 自评分数不能单独决定 checkpoint；固定验证集和图像干预指标负责回归门控。", "4. 记录来源、许可证、抓取时间和用途，保证可追溯。", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(rows)} sources to {OUT}")
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
