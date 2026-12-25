# 项目总结与快速导览

更新时间：2026-12-25  
项目位置：`D:\MOD\text`

## 一、你的需求目标

你希望做一套**本地运行、自训练、自我审查、可视化监控的多模态模型系统**，具体目标包括：

1. 根据本机硬件选择合适的开源多模态模型。
2. 训练模型识别图片、阅读文字、理解代码、阅读图表和理解短文。
3. 模型训练过程能够自动评估、自动审查、发现退化时自动回滚。
4. 建立训练日志、指标曲线、硬件状态和 checkpoint 记录。
5. 做一个现代化可视化网站，实时查看训练和模型能力。
6. 参考最新论文和开源社区方案，不只使用传统微调。
7. 逐步形成多个能力 Adapter，未来支持模型工具化和按需调用。
8. 提供类似公司开发者平台的 API 网站、API Key 和 Claude Desktop 兼容接口。
9. 训练后用 MMMU、MathVista、ChartQA、HumanEval、MBPP 等公开高难度测试。
10. 所有实验方案、参数、指标、曲线和失败过程必须真实记录，不得伪造或美化。

## 二、这段对话中完成的工作

### 1. 硬件与环境

确认本机条件：

- NVIDIA RTX 4060 Laptop
- 8 GB 显存
- 16 GB 内存
- Windows 11
- Python 3.13
- CUDA 可用

因此采用轻量训练路线，而不是全参数训练。

### 2. 模型演进

#### v1

- `Qwen2-VL-2B-Instruct`
- LoRA
- 基础规则化视觉问答

#### v2

- 加入语义评分
- 图像模糊干预
- 幻觉负样本
- 视觉证据依赖检查
- 回归保护和经验日志

#### v3 / Stage 1

- 升级到 `Qwen2.5-VL-3B-Instruct`
- 4-bit NF4 QLoRA
- LoRA+ 参数组
- 断点续训
- 能力均衡评估
- 能力分项记录
- API 和开发者服务

### 3. 数据建设

当前保留：

- `data/dataset_v3.jsonl`
- `data/dataset_stage1.jsonl`
- `data/v3_images`
- `data/external`：Twemoji 图片，CC-BY-4.0，有许可证和 SHA-256
- `data/benchmarks`：MMMU、MathVista、ChartQA、HumanEval、MBPP、HumanEvalPlus、MBPPPlus

Stage 1 增加了：

- 视觉数学
- 图表理解
- 代码执行
- 图像识别

### 4. 训练系统

已实现：

- 每轮训练前评估
- 训练后评估
- 语义评分和严格评分
- 图像模糊/遮挡证据检查
- 幻觉误报检测
- 能力分项评分
- 困难样本记录
- checkpoint 保存
- 指标退化自动回滚
- 断点续训
- 每轮训练经验归纳
- 数据集 fingerprint，避免不同测试集结果误比较

### 5. 可视化网站

监控面板：

- `http://127.0.0.1:7860`

展示：

- 当前轮次
- 综合质量
- 视觉精确率
- 语义匹配
- 视觉证据依赖
- 幻觉误报
- loss 曲线
- 能力矩阵
- GPU、显存、温度、功耗
- 回滚记录
- 训练经验
- 实时日志

### 6. API 与开发者服务

已实现：

- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`
- `POST /v1/messages`
- `POST /api/chat`
- `GET /admin/keys`
- `POST /admin/keys`
- `DELETE /admin/keys/{id}`
- `GET /admin/usage`

支持：

- API Key 鉴权
- Developer / Admin 角色
- 调用记录
- OpenAI 兼容格式
- Anthropic Claude Desktop 兼容格式
- 图片输入
- 网页开发者控制台

API 服务入口：

- `src/serve_model.py`
- `start_api.ps1`
- `start_api.bat`

### 7. 研究与开源资料

已调研并记录：

- RuleZero
- VisionSI
- PROVE / Consensus Is Not Evidence
- CLOSE
- RouteLLM
- VL-RouterBench
- S-LoRA
- Punica
- HuggingGPT / JARVIS
- VISPROG
- ViperGPT
- LoRAHub
- AdapterSoup
- AdapterFusion
- PowerInfer

研究文档：

- `docs/research.md`
- `docs/research_model_tools.md`
- `docs/decision_log.md`
- `docs/benchmark_plan.md`
- `docs/next_training_plan.md`
- `docs/experiment_integrity.md`

## 三、训练和测试成果

### Stage 1 训练

- 训练完成：40 轮
- 最佳轮次：36
- 最佳验证综合质量：`0.881`
- 最终测试综合质量：`0.884`
- 幻觉误报：`0`
- 视觉证据依赖：`95%`

最终测试能力：

| 能力 | 结果 |
|---|---:|
| 视觉数学 | 95.8% |
| 图表理解 | 94.1% |
| 代码理解 | 100% |
| 图像识别严格 | 44.4% |
| 图像识别语义 | 55.6% |
| 文本准确率 | 72.9% |

### 公开基准测试

| 测试集 | 样本 | 当前结果 |
|---|---:|---:|
| MMMU Accounting | 30 | 46.7% |
| MMMU Art | 30 | 56.7% |
| MathVista testmini | 50 | 12.0% |
| ChartQA test | 50 | 56.0% |
| HumanEval | 30 | 80.0% pass@1 |
| HumanEvalPlus | 30 | 73.3% pass@1 |
| MBPP Sanitized | 30 | 50.0% pass@1 |
| MBPPPlus | 30 | 46.7% pass@1 |

测试报告：

- `docs/top_benchmark_report.md`
- `runs/top_benchmark_results.json`

## 四、当前主要短板

1. MathVista 视觉数学仍然较弱。
2. 真实 ChartQA 图表理解没有明显提升。
3. 图像识别官方标签匹配较弱。
4. MBPP / MBPPPlus 代码边界能力不稳定。
5. 当前训练数据仍以程序生成和抽样公开题为主，真实业务数据不足。
6. 多模型路由、多个 Adapter、模型缓存和任务 DAG 还没有完整落地。

## 五、下一阶段方向

1. 拆分独立 Adapter：
   - 数学
   - 图表
   - 代码
   - OCR / 文档
   - 通用巩固
2. 使用训练来源做专项训练，官方测试集只做评测。
3. 加入更多真实数学图表、复杂文档和代码测试。
4. 训练代码时执行单元测试，使用 pass@1 门控。
5. 保留每轮完整逐样本输出、参数快照、数据版本和曲线原始数据。
6. 逐步加入模型路由、Adapter 热切换、任务 DAG 和缓存预取。

## 六、重要项目原则

> 所有实验方案、过程、算法、参数、指标和曲线必须真实记录，不得伪造、美化、外推或用推测值冒充实测结果。

详细规范：

- `docs/experiment_integrity.md`
- `EXPERIMENT_LEDGER.md`
- `data/deletion_manifest.json`
