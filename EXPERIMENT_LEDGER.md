# 实验过程与清理记录

## 已完成实验

1. **v1 基线**：Qwen2-VL-2B + LoRA，规则化视觉问答。
2. **v2 研究增强**：Qwen2-VL-2B，视觉干预、幻觉检测、语义评分。
3. **v3 容量升级**：Qwen2.5-VL-3B + 4-bit QLoRA，能力均衡评测、断点续训、API。
4. **公开基准测试**：MMMU、MathVista、ChartQA、HumanEval/Plus、MBPP/Plus。
5. **API/开发者服务**：密钥鉴权、OpenAI 兼容接口、Anthropic `/v1/messages` 接口。

## 保留内容

- `artifacts/base_model_v3`：当前 3B 基础模型
- `artifacts/best_adapter_v3`：当前最佳 Adapter
- `data/dataset_v3.jsonl`、`data/v3_images`：当前训练/评测数据
- `data/benchmarks`：MMMU、MathVista、ChartQA、HumanEval、MBPP 测试材料
- `data/external`：Twemoji 外部图片与许可证清单
- `docs`、`src`、`tests`：项目代码和研究记录
- `runs/top_benchmark_results.json`：公开基准结果
- `runs/benchmark_v3_local.json`：本地公开代理测试结果

## 清理内容

以下内容属于旧实验、重复 checkpoint、烟雾测试或不再使用的基础模型，删除后只在实验台账中保留状态记录：

- `artifacts/base_model`：旧 2B 基础模型
- `artifacts/adapters`：v1 Adapter
- `artifacts/adapters_v2`：v2 Adapter
- `artifacts/best_adapter`、`artifacts/best_adapter_v2`
- `artifacts/smoke_*`、`artifacts/v3_before_opt_*`
- `artifacts/adapters_v3/round_*`：中间轮次 checkpoint，保留 `best_adapter_v3`
- `data/dataset.jsonl`、`data/dataset_v2.jsonl`、`data/images`
- `runs` 中旧 smoke / baseline / v2 / failed-run 目录
- `runs` 中旧训练输出日志和临时下载日志

## 删除状态

状态：`archived-as-experiment-marker`  
说明：删除的是旧实验产物和重复 checkpoint，不代表实验结果丢失；关键指标、报告、来源和最佳模型均已保留。
