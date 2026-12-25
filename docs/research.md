# 研究与开源资料

本项目采用的不是单一论文方法，而是把最新公开研究转化为可验证的本地训练闭环。

## 研究映射

- [RuleZero: Rule-First Self-Play for Visual Reasoning](https://arxiv.org/abs/2612.23921)：Rule-governed synthetic tasks, code-verified labels, visual/text modality mirrors.
- [Consensus Is Not Evidence: Rethinking Self-Reward for Test-Time VLM Improvement](https://arxiv.org/abs/2612.14308)：Avoid majority-vote self-reward; use semantic support, uncertainty and visual intervention signals.
- [Do Self-Improving Vision-Language Agents Really Learn to See?](https://arxiv.org/abs/2611.39061)：Detect evidence drift with image blur/ablation and visual dependence metrics.
- [CLOSE: Calibrated Label-free Online Self-Evaluating Verifier](https://arxiv.org/abs/2611.28589)：Object hallucination probes and rank-based calibrated verification.
- [Tuning Large Multimodal Models for Videos using RLAIF](https://arxiv.org/abs/2402.03746)：AI-feedback reward model as an auxiliary signal; never replace deterministic labels.
- [DoRA: Weight-Decomposed Low-Rank Adaptation](https://arxiv.org/abs/2402.09353)：Optional stronger adapter parameterization for constrained local training.

## 开源参考

- [beita6969/BaseRSI](https://github.com/beita6969/BaseRSI)：Recursive self-improvement / harness internalization reference.
- [AMAP-ML/RISE](https://github.com/AMAP-ML/RISE)：Reliable improvement in self-evolving VLMs; regression-aware loop.
- [yonseivnl/vlm-rlaif](https://github.com/yonseivnl/vlm-rlaif)：Open-source RLAIF implementation reference.

## 候选模型

- `Qwen/Qwen2-VL-2B-Instruct`：current local baseline，许可证 `Apache-2.0`
- `Qwen/Qwen2.5-VL-3B-Instruct`：candidate upgrade，许可证 `Apache-2.0`
- `Qwen/Qwen3-VL-2B-Instruct`：candidate upgrade，许可证 `Apache-2.0`
- `HuggingFaceTB/SmolVLM2-2.2B-Instruct`：efficient candidate，许可证 `Apache-2.0`

## 落地原则

1. 外部资料只做方法参考和公开模型/数据源管理，不把许可证不清晰的数据混入训练。
2. 视觉任务的训练标签优先由程序规则生成，避免伪标签污染。
3. 自评分数不能单独决定 checkpoint；固定验证集和图像干预指标负责回归门控。
4. 记录来源、许可证、抓取时间和用途，保证可追溯。
