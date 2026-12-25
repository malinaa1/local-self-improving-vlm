# 大厂多模态测试集方案

训练结束后使用下面这套分层测试集。重点不是单看一个总分，而是分别检查视觉识别、OCR、图表、数学、文档、真实图像和幻觉控制。

## 1. 通用多模态能力

- **MMBench / MMBench-CN**  
  综合视觉问答、空间关系、常识和细节识别。很多开源模型会把它作为主要通用测试。

- **SEED-Bench / SEED-Bench-2**  
  覆盖感知、关系、动作、场景理解和生成式理解，适合测“看得懂不像只会背题”。

- **MME**  
  分为 Perception 和 Cognition 两部分，适合拆开看模型是视觉感知弱还是推理弱。

## 2. 专家与复杂推理

- **MMMU / MMMU-Pro**  
  大学科水平、多学科、图表和复杂图文推理，是当前大模型常用来展示综合能力的测试。

- **MathVista**  
  数学公式、几何图形、图表、函数图和视觉数学题，重点测试视觉条件下的推理。

## 3. 阅读、OCR 与文档

- **OCRBench / OCRBench v2**  
  场景文字、文字定位、文字识别、文本问答。

- **DocVQA**  
  文档截图、表格、票据、报告阅读。

- **TextVQA**  
  图片中出现的文字和视觉问题结合。

## 4. 图表和真实图片

- **ChartQA**  
  柱状图、折线图、表格、图例、数值比较和图表推理。

- **RealWorldQA**  
  真实生活照片、空间关系、物体属性、自然场景理解。

## 5. 幻觉和视觉证据

- **POPE**  
  专门测试模型是否会说“图里有某个物体”，但实际图里不存在。

- **MMVP / visual grounding 类测试**  
  检查模型是否真的依赖图像，而不是只根据问题文字猜测。

## 6. 建议的本地执行方式

由于本地只有 8 GB 显存，不建议一次跑完整大测试集。训练结束后：

1. 每个测试集抽取固定样本集
2. 记录模型原始答案
3. 记录严格准确率和语义准确率
4. 记录图片模糊后的答案变化
5. 记录不存在物体的误报率
6. 保存每个样本的耗时、显存和输出长度
7. 生成统一报告

## 7. 评测结果应分成这些指标

```text
general_vqa
mmbench
seed_bench
mme_perception
mme_cognition
mmmu
mathvista
chartqa
ocrbench
docvqa
textvqa
realworldqa
pope_hallucination
visual_grounding
latency
peak_vram
```

## 8. 推荐优先级

训练结束后优先测试：

1. OCRBench / DocVQA
2. ChartQA
3. MathVista
4. RealWorldQA
5. POPE
6. MMBench
7. MMMU
8. SEED-Bench

原因是当前模型最容易出现的问题是：合成题表现好，但复杂真实视觉、OCR、图表和视觉证据依赖仍不足。

## 9. 公开工具

- [VLMEvalKit](https://github.com/open-compass/VLMEvalKit)：支持大量多模态模型和基准。
- [OpenCompass](https://github.com/open-compass/opencompass)：统一模型评测平台。
- [MMMU](https://arxiv.org/abs/2311.16502)
- [SEED-Bench](https://arxiv.org/abs/2307.16125)
- [MathVista](https://arxiv.org/abs/2310.02255)
- [OCRBench](https://arxiv.org/abs/2305.07333)
- [ChartQA](https://arxiv.org/abs/2203.10244)
