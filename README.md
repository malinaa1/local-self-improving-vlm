# 本地自迭代多模态模型训练与监控系统

这是一个面向 RTX 4060 Laptop / 8 GB 显存的轻量多模态模型训练闭环。

## 当前推荐：研究增强版 v3

```powershell
.\.venv\Scripts\python.exe src\run_all_v3.py --rounds 120 --steps-per-round 12 --duration-minutes 240
```

启动后打开：

http://127.0.0.1:7860

## v3 核心升级

- 底座从 `Qwen2-VL-2B` 扩大到 `Qwen2.5-VL-3B-Instruct`
- 使用 4-bit NF4 QLoRA，控制 8 GB 显存
- LoRA+ 参数组：LoRA A / B 使用不同学习率
- 能力扩展：图像识别、文字阅读、代码理解、图表阅读、短文理解
- 训练 / 验证 / 测试拆分，防止验证集过窄
- RuleZero 风格规则生成标签，视觉 / 文本镜像
- 图像模糊干预、视觉依赖和 evidence drift 指标
- 目标幻觉负样本探测
- 每轮生成能力分项教训，下一轮自动加权弱能力
- 外部安全数据：Twemoji 14.0.2，CC-BY-4.0，记录 URL、许可证、SHA-256

## 数据与研究

- `data/dataset_v3.jsonl`：v3 训练集
- `data/external/twemoji_manifest.jsonl`：外部图片来源清单
- `data/research_sources.jsonl`：论文、开源仓库、候选模型来源清单
- `docs/research.md`：研究映射
- `docs/decision_log.md`：用户引导与架构取舍
- `runs/lessons_v3.md`：训练经验归纳

## 训练记录

- `runs/rounds_v3.jsonl`：每轮能力指标
- `runs/status_v3.json`：当前状态
- `runs/final_test_v3.json`：最终测试集结果
- `artifacts/best_adapter_v3`：v3 最佳 LoRA
- `runs/lessons_v3.jsonl`：下一轮课程动作

## 旧版本

v1 / v2 基线记录在 `runs/baseline_20261224/` 与 `runs/v2_initial_20261224/`。  
v2 的主要结论是：准确率快速提升，但模型存在图像证据依赖不足，因此 v3 增加了反事实视觉训练和能力分项评估。

## 立即使用当前最佳模型

```powershell
.\.venv\Scripts\python.exe src\infer.py --image "D:\path\to\image.png" --question "请识别图中的内容"
```

可选参数：

```powershell
--max-new-tokens 128
```

默认加载原版底座 `artifacts/base_model_v3`（对照测试显示它比当前 Adapter 更可靠）。需要测试某个 Adapter 时加 `--adapter`：

```powershell
.\.venv\Scripts\python.exe src\infer.py --image "D:\path\to\image.png" --question "请识别图中的内容" --adapter artifacts\best_adapter_v3
```

## 本地 API 服务

启动 API + 网页聊天界面：

```powershell
.\.venv\Scripts\python.exe src\serve_model.py
```

网页地址：

http://127.0.0.1:8000

API 地址：

- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`
- `POST /api/chat`

OpenAI 兼容调用示例：

```powershell
$body = @{
  messages = @(@{ role = "user"; content = "What is 2+2?" })
  max_tokens = 32
} | ConvertTo-Json -Depth 8

Invoke-RestMethod -Uri http://127.0.0.1:8000/v1/chat/completions `
  -Method Post -ContentType application/json -Body $body
```

多模态图片调用：

```powershell
$body = @{
  image_path = "D:\path\to\image.png"
  question = "图里是什么？"
  max_tokens = 128
} | ConvertTo-Json -Depth 8

Invoke-RestMethod -Uri http://127.0.0.1:8000/v1/chat/completions `
  -Method Post -ContentType application/json -Body $body
```

## API 密钥

首次启动会生成本机开发者凭据，保存在：

`data/api_credentials.json`

包含：

- `developer_key`：调用模型
- `admin_key`：创建 / 查看 / 撤销开发者密钥

网页控制台：

http://127.0.0.1:8000

开发者调用必须携带：

```http
Authorization: Bearer <developer_key>
```

管理员密钥管理：

- `GET /admin/keys`
- `POST /admin/keys`
- `DELETE /admin/keys/{id}`
- `GET /admin/usage`

## Claude Desktop / Anthropic 兼容接口

CCswitch 或 Claude Desktop 可使用：

```text
POST /v1/messages
X-Api-Key: <developer_key>
```

请求地址填写：

```text
http://127.0.0.1:8000
```

不要填写 `/v1` 或末尾斜杠。模型映射开启，把 `claude-sonnet-* / claude-opus-* / claude-haiku-*` 映射到：

```text
local-qwen2.5-vl-3b-v3
```

不要勾选 1M 上下文，当前本地模型窗口约为 128K。

## 公开基准复现

一条命令跑完当前 8 个公开基准（MMMU Accounting/Art、MathVista testmini、ChartQA test、HumanEval、HumanEvalPlus、MBPP Sanitized、MBPPPlus）：

```powershell
.\.venv\Scripts\python.exe src\run_all_benchmarks.py
```

结果写入 `runs/benchmark_results.json`。快速冒烟检查管道可用：

```powershell
.\.venv\Scripts\python.exe src\run_all_benchmarks.py --smoke
```

官方 test/testmini 数据只做评测，不参与训练。大型 parquet 文件不进入 Git，其来源、许可证与 SHA-256 记录在 `data/benchmarks/manifest.json`。

## 回归门控

对任意“底座 + Adapter”组合跑 8 个公开基准，并与基线对比，输出每个基准的涨跌和“通过/回退”结论：

```powershell
# 测试某个新 Adapter，并与原版底座基线对比
.\.venv\Scripts\python.exe src\gate.py --adapter artifacts\best_adapter_v3

# 只测原版底座
.\.venv\Scripts\python.exe src\gate.py
```

结果写入 `runs/gate_result.json`。默认允许每项下降 3 个百分点以内，可用 `--tolerance 0.05` 调整；用 `--smoke` 快速检查管道。基线默认是 `runs/benchmark_results_base.json`，可用 `--baseline` 换成其它结果文件。

## 实验真实性

本项目执行以下原则：所有实验方案、过程、算法、参数、指标和曲线必须真实记录，不得伪造、美化、外推或用推测值冒充实测结果。详见 [experiment_integrity.md](D:/MOD/text/docs/experiment_integrity.md)。
