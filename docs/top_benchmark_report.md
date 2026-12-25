# Stage 1 后公开基准测试报告

测试模型：`Qwen2.5-VL-3B-Instruct + best_adapter_v3`  
测试集均为公开 benchmark 抽样，官方 test / testmini 不参与训练。  
测试日期：2026-12-25。

## 多模态

| 测试集 | 样本 | 当前结果 | 上一轮 | 变化 |
|---|---:|---:|---:|---:|
| MMMU Accounting | 30 | **46.7%** | 46.7% | 持平 |
| MMMU Art | 30 | **56.7%** | 53.3% | +3.4pp |
| MathVista testmini | 50 | **12.0%** | 14.0% | -2.0pp |
| ChartQA test | 50 | **56.0%** | 58.0% | -2.0pp |

## 代码

| 测试集 | 样本 | 当前 pass@1 | 上一轮 | 变化 |
|---|---:|---:|---:|---:|
| HumanEval | 30 | **80.0%** | 73.3% | +6.7pp |
| HumanEvalPlus | 30 | **73.3%** | 70.0% | +3.3pp |
| MBPP Sanitized | 30 | **50.0%** | 56.7% | -6.7pp |
| MBPPPlus | 30 | **46.7%** | 50.0% | -3.3pp |

## 结论

- HumanEval 系列提升，说明代码生成和函数实现能力增强。
- MMMU Art 有小幅提升。
- MathVista 和 ChartQA 没有提升，说明 Stage 1 的程序生成数学/图表数据不足以覆盖官方真实题分布。
- MBPP 系列下降，说明代码训练存在任务间干扰，后续应拆分代码 Adapter。
- 当前最需要改进的仍是视觉数学、真实图表和图像识别。

详细数据：[top_benchmark_results.json](D:/MOD/text/runs/top_benchmark_results.json)
