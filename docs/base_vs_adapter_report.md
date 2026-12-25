# 原版底座 vs 微调 Adapter 对照测试

测试日期：2026-12-25

目的：回答“Stage 1 微调后的 Adapter 是否真的优于原版 Qwen2.5-VL-3B-Instruct”。

方法：用同一套提示词、抽样方式和评分代码，分别加载“原版底座（不加载 Adapter）”和“`best_adapter_v3`”，跑相同的 8 个公开基准子集。

## 结果

| 测试集 | 样本 | 原版底座 | Adapter | 差值（Adapter - 原版） |
|---|---:|---:|---:|---:|
| MMMU Accounting | 30 | 37.0% | 46.7% | +9.7pp |
| MMMU Art | 30 | 53.0% | 56.7% | +3.7pp |
| MathVista testmini | 50 | 10.0% | 12.0% | +2.0pp |
| ChartQA test | 50 | 60.0% | 56.0% | -4.0pp |
| HumanEval | 30 | 90.0% | 80.0% | -10.0pp |
| HumanEvalPlus | 30 | 83.0% | 73.3% | -9.7pp |
| MBPP Sanitized | 30 | 60.0% | 50.0% | -10.0pp |
| MBPPPlus | 30 | 50.0% | 46.7% | -3.3pp |

原始数据：

- 原版底座：[benchmark_results_base.json](D:/MOD/text/runs/benchmark_results_base.json)
- Adapter：[top_benchmark_results.json](D:/MOD/text/runs/top_benchmark_results.json)

## 结论

1. 在 4 个代码基准上，原版底座全面优于 Adapter，HumanEval、HumanEvalPlus、MBPP 各低约 10 个百分点。说明 Stage 1 的合成训练对代码能力造成了明显的负迁移。
2. ChartQA 原版略好，MathVista 两者都只有 10%–12%，说明微调没有带来真实图表/数学能力的提升，且当前 MathVista 的绝对分数还受到“只提取最后一个数字”的评分方式影响，后续应一并修正评分。
3. Adapter 仅在 MMMU Accounting（+9.7pp）和 Art（+3.7pp）上略高，但样本量只有 30，Accounting 的 9.7pp 大约相当于 3 个样本，需要在更大样本上复测才能确认不是噪声。
4. 总体判断：当前 `best_adapter_v3` 不能作为“更强模型”对外使用；在通用能力和代码能力上，原版底座是更可靠的默认选择。

## 后续行动

- 通用推理和 API 服务默认改用原版底座，Adapter 仅保留为实验产物。
- 任何继续训练都必须从原版底座出发，并把这份对照加入真实基准门控，避免再次出现“合成指标上升、真实能力下降”却不被发现。
- 修正在真实基准上的评分和抽样协议，并在更大样本上复核 MMMU 两项。
