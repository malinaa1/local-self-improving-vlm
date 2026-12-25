from pathlib import Path
p = Path("src/eval_v2.py")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "\"quality\": 0.65 * visual[\"exact\"] + 0.15 * visual[\"f1\"] + 0.10 * visual_dependence + 0.10 * (1.0 - hallucination_fp),",
    "\"quality\": 0.45 * visual[\"exact\"] + 0.15 * visual[\"f1\"] + 0.25 * visual_dependence + 0.15 * (1.0 - hallucination_fp),",
)
p.write_text(s, encoding="utf-8")
