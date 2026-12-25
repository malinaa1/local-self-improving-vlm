# v3 训练经验与课程策略

## 第 1 轮
- 质量：0.876，较上一轮 +0.000
- chart: visual=0.900, text=0.900, grounding=1.000
- code: visual=1.000, text=0.900, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.300, text=0.600, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.40，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 2 轮
- 质量：0.890，较上一轮 +0.014
- chart: visual=1.000, text=0.900, grounding=1.000
- code: visual=1.000, text=0.900, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.300, text=0.500, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.40，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 3 轮
- 质量：0.890，较上一轮 +0.000
- chart: visual=1.000, text=0.900, grounding=1.000
- code: visual=1.000, text=0.900, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.300, text=0.600, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.40，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 4 轮
- 质量：0.915，较上一轮 +0.025
- chart: visual=1.000, text=0.900, grounding=1.000
- code: visual=1.000, text=0.900, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.60，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 5 轮
- 质量：0.905，较上一轮 -0.010
- chart: visual=1.000, text=0.900, grounding=1.000
- code: visual=1.000, text=0.900, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.500, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.50，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 6 轮
- 质量：0.901，较上一轮 -0.004
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.300, text=0.500, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.50，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 7 轮
- 质量：0.918，较上一轮 +0.018
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.500, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.60，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 8 轮
- 质量：0.915，较上一轮 -0.003
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.60，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 9 轮
- 质量：0.915，较上一轮 -0.000
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.60，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 10 轮
- 质量：0.925，较上一轮 +0.010
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 11 轮
- 质量：0.904，较上一轮 -0.021
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.50，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 12 轮
- 质量：0.915，较上一轮 -0.010
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.60，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 13 轮
- 质量：0.915，较上一轮 -0.000
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.500, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.60，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 14 轮
- 质量：0.905，较上一轮 -0.011
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.500, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- image_recognition 视觉准确率仅 0.50，下一轮需要提高该能力样本和变体权重。
- 课程动作：upweight:image_recognition

## 第 15 轮
- 质量：0.926，较上一轮 +0.001
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 16 轮
- 质量：0.927，较上一轮 +0.000
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 17 轮
- 质量：0.927，较上一轮 +0.000
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.500, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。

## 第 18 轮
- 质量：0.927，较上一轮 +0.000
- chart: visual=1.000, text=1.000, grounding=1.000
- code: visual=1.000, text=1.000, grounding=0.600
- comprehension: visual=1.000, text=1.000, grounding=1.000
- image_recognition: visual=0.400, text=0.400, grounding=1.000
- reading: visual=1.000, text=1.000, grounding=1.000
- 各能力维度整体稳定，可逐步扩大跨能力组合样本。
