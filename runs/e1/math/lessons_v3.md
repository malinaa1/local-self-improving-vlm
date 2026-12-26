# v3 训练经验与课程策略

## 第 1 轮
- 质量：0.769，较上一轮 +0.000
- math_visual: visual=0.692, text=0.846, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 2 轮
- 质量：0.769，较上一轮 +0.000
- math_visual: visual=0.692, text=0.846, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 3 轮
- 质量：0.769，较上一轮 +0.000
- math_visual: visual=0.692, text=0.846, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 4 轮
- 质量：0.712，较上一轮 -0.058
- math_visual: visual=0.615, text=0.846, grounding=1.000
- math_visual 视觉准确率仅 0.62，下一轮需要提高该能力样本和变体权重。
- 综合指标回退，建议降低学习率或回滚 checkpoint。
- 课程动作：upweight:math_visual

## 第 5 轮
- 质量：0.769，较上一轮 +0.000
- math_visual: visual=0.692, text=0.846, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 6 轮
- 质量：0.769，较上一轮 +0.000
- math_visual: visual=0.692, text=0.846, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。
