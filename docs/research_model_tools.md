# 多模型工具化、任务路由与缓存调度研究

调研范围：开源社区、arXiv 论文、模型服务系统、多模态任务分解、LoRA 多适配器调度。  
调研日期：2026-12-24。本文只整理已有方案，不给出实施改造计划。

## 一、与你的“模型当工具、按需拿取”最接近的方案

### 1. HuggingGPT / JARVIS：任务分析器 + 模型选择器 + 执行器 + 汇总器

- 论文：[HuggingGPT: Solving AI Tasks with ChatGPT and its Friends](https://arxiv.org/abs/2303.17580)
- 开源：[microsoft/JARVIS](https://github.com/microsoft/JARVIS)，MIT
- 思路：
  1. 控制模型接收任务
  2. 拆解成多个 AI 子任务
  3. 为每个子任务选择合适的 Hugging Face 模型
  4. 调用模型执行
  5. 汇总结果

与你的想法高度一致：模型不是单一入口，而是一个能力工具池。

### 2. VISPROG：把视觉任务编译成可执行程序

- 论文：[Visual Programming: Compositional visual reasoning without training](https://arxiv.org/abs/2211.11559)
- 核心思路：LLM 根据问题生成 Python 程序，程序调用视觉模块、OCR、检测、计数、绘图等工具。

对应你的“任务前分析、按顺序拿模型”：这里把模型调用顺序显式编译成了任务程序。

### 3. ViperGPT：视觉推理通过 Python 执行

- 论文：[ViperGPT: Visual Inference via Python Execution for Reasoning](https://arxiv.org/abs/2303.08128)
- 核心思路：不把视觉和推理压到一个端到端模型，而是生成代码，通过代码组合视觉 API 和逻辑计算。

适合复杂任务：图表读数、OCR、代码分析、再综合回答，可以按阶段执行。

### 4. TaskMatrix / ToolLLM / Gorilla：模型连接外部工具

- [TaskMatrix.AI](https://arxiv.org/abs/2303.16434)
- [ToolLLM](https://arxiv.org/abs/2307.16789)
- [Gorilla](https://arxiv.org/abs/2305.15334)

共同点：模型负责理解、规划和调用工具，不必把所有能力都训练进同一个模型。

## 二、模型路由器：用什么、什么时候用

### 1. RouteLLM

- 论文：[RouteLLM: Learning to Route LLMs with Preference Data](https://arxiv.org/abs/2406.18665)
- 开源：[lm-sys/RouteLLM](https://github.com/lm-sys/RouteLLM)，Apache-2.0，约 5.8k stars
- 核心思路：使用偏好数据训练路由器，在强模型和低成本模型之间选择。

### 2. RouterBench

- 论文：[RouterBench: A Benchmark for Multi-LLM Routing System](https://arxiv.org/abs/2403.12031)
- 价值：系统化评估模型路由，而不是只看单模型准确率。

### 3. Universal Model Routing

- 论文：[Universal Model Routing for Efficient LLM Inference](https://arxiv.org/abs/2502.08773)
- 价值：研究路由器如何推广到固定模型池之外，适合你未来不断加入新专家模型的场景。

### 4. VL-RouterBench

- 论文：[VL-RouterBench: A Benchmark for Vision-Language Model Routing](https://arxiv.org/abs/2512.23562)
- 价值：专门评估视觉语言模型路由，直接对应多模态“用什么模型”。

### 5. Confidence-Guided Stepwise Model Routing

- 论文：[Confidence-Guided Stepwise Model Routing for Cost-Efficient Reasoning](https://arxiv.org/abs/2511.06190)
- 价值：不是一次决定所有模型，而是按推理步骤、按置信度逐级路由。

### 6. Pro-Router

- 论文：[Pro-Router: Token-Aware Progressive Model Routing](https://arxiv.org/abs/2608.28726)
- 价值：从请求级路由发展到 token/阶段级渐进式路由，适合长任务和多阶段多模态任务。

### 7. FlyRoute

- 论文：[FlyRoute: Self-Evolving Agent Profiling via Data Flywheel for Adaptive Task Routing](https://arxiv.org/abs/2605.22057)
- 价值：路由配置和专家能力档案随实际表现自动更新，符合“每次训练后总结规律”的需求。

## 三、LoRA / Adapter 的按需加载与多专家服务

### 1. S-LoRA

- 论文：[S-LoRA: Serving Thousands of Concurrent LoRA Adapters](https://arxiv.org/abs/2311.03285)
- 开源：[S-LoRA/S-LoRA](https://github.com/S-LoRA/S-LoRA)，Apache-2.0，约 1.9k stars
- 价值：共享一个底座，同时服务大量 LoRA Adapter。

### 2. Punica

- 论文：[Punica: Multi-Tenant LoRA Serving](https://arxiv.org/abs/2310.18547)
- 开源：[punica-ai/punica](https://github.com/punica-ai/punica)，Apache-2.0，约 1.2k stars
- 价值：多个 LoRA 模型共享 GPU 执行，减少重复加载。

### 3. vLLM Multi-LoRA

- 开源：[vllm-project/vllm](https://github.com/vllm-project/vllm)，Apache-2.0，约 99.5k stars
- 价值：生产级 LLM 服务引擎，支持多 LoRA、批处理和高效 KV cache。

### 4. PEFT

- 开源：[huggingface/peft](https://github.com/huggingface/peft)，Apache-2.0，约 22k stars
- 价值：Adapter、LoRA、DoRA 等参数高效训练和加载基础设施。

### 5. LoRAHub / AdapterSoup / AdapterFusion

- [LoRAHub](https://arxiv.org/abs/2307.13269)：动态组合多个 LoRA。
- [AdapterSoup](https://arxiv.org/abs/2302.07027)：对多个 Adapter 权重进行平均组合。
- [AdapterFusion](https://arxiv.org/abs/2005.00247)：融合多个任务 Adapter，减少灾难性遗忘。

这说明“用什么拿什么”不仅可以路由，还可以组合，但组合容易产生能力干扰，需要验证器和回归门控。

## 四、内存层级、预取与热冷缓存

### PowerInfer

- 论文：[PowerInfer: Fast Large Language Model Serving with a Consumer-grade GPU](https://arxiv.org/abs/2312.12456)
- 核心思路：利用 LLM 推理中的局部性，把热点权重/激活放在 GPU，把冷数据放在 CPU/内存层级。

对你提出的“下个模型提前放内存、不用放辅存”最有启发，但 PowerInfer 主要针对权重/神经元局部性，不等同于完整模型预取。

## 五、社区编排框架

- [LangGraph](https://github.com/langchain-ai/langgraph)：MIT，约 46.7k stars，适合建模任务状态机和多阶段执行。
- [DSPy](https://github.com/stanfordnlp/dspy)：MIT，约 39.6k stars，适合把模型调用和验证逻辑程序化。
- [vLLM Semantic Router](https://github.com/vllm-project/semantic-router)：Apache-2.0，约 6.9k stars，适合语义路由。

## 六、研究结论

1. **完全拆成多个独立大模型**可行但成本高；更成熟的做法是共享底座 + 多 LoRA/Adapter。
2. **任务分析器、模型路由器、执行器、验证器**是四类不同组件。
3. **模型预取**应优先预取 Adapter、Processor、Tokenizer 和任务上下文，而不是频繁搬运完整模型。
4. **多模态路由已经成为独立研究方向**，VL-RouterBench、Pro-Router 说明它不只是工程技巧。
5. **路由必须有验证器**：RouterBench、RouteLLM 和置信度逐步路由都强调成本与质量的联合控制。
6. **动态组合 Adapter**可做，但必须防止能力干扰、输出漂移和错误路由。
7. 对 8 GB 显存的本地系统，最符合研究现状的结构是：
   `共享 VLM 底座 + 多能力 Adapter + 任务 DAG + 热/温/冷缓存 + 验证器`。
