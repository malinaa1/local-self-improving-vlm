from pathlib import Path
p = Path("src/eval_v2.py")
s = p.read_text(encoding="utf-8")
s = s.replace("from scoring import exact_score, normalize, token_f1", "from scoring import exact_score, normalize, semantic_score, token_f1")
s = s.replace(
    '            "exact": exact_score(pred, row.get("answer", "")),\n            "f1": token_f1(pred, row.get("answer", "")),',
    '            "exact": exact_score(pred, row.get("answer", "")),\n            "semantic_exact": semantic_score(pred, row.get("answer", ""), row.get("task_type")),\n            "f1": token_f1(pred, row.get("answer", "")),',
)
s = s.replace(
    '    return {\n        "exact": sum(x["exact"] for x in scored) / max(1, len(scored)),\n        "f1": sum(x["f1"] for x in scored) / max(1, len(scored)),\n        "predictions": scored,\n    }',
    '    return {\n        "exact": sum(x["exact"] for x in scored) / max(1, len(scored)),\n        "semantic_exact": sum(x["semantic_exact"] for x in scored) / max(1, len(scored)),\n        "f1": sum(x["f1"] for x in scored) / max(1, len(scored)),\n        "predictions": scored,\n    }',
)
s = s.replace(
    '            "visual_exact": sum(p["exact"] for p in subset) / max(1, len(subset)),',
    '            "visual_exact": sum(p["exact"] for p in subset) / max(1, len(subset)),\n            "visual_semantic": sum(p.get("semantic_exact", p["exact"]) for p in subset) / max(1, len(subset)),',
)
s = s.replace(
    '    metrics = {\n        **{f"visual_{k}": v for k, v in visual.items() if k != "predictions"},\n        **{f"text_{k}": v for k, v in text.items() if k != "predictions"},',
    '    metrics = {\n        **{f"visual_{k}": v for k, v in visual.items() if k != "predictions"},\n        **{f"text_{k}": v for k, v in text.items() if k != "predictions"},\n        "visual_semantic": visual.get("semantic_exact", visual["exact"]),\n        "text_semantic": text.get("semantic_exact", text["exact"]),',
)
s = s.replace(
    '        "quality": 0.45 * visual["exact"] + 0.15 * visual["f1"] + 0.25 * visual_dependence + 0.15 * (1.0 - hallucination_fp),',
    '        "quality": 0.50 * visual.get("semantic_exact", visual["exact"]) + 0.10 * visual["exact"] + 0.15 * visual["f1"] + 0.10 * visual_dependence + 0.15 * (1.0 - hallucination_fp),',
)
p.write_text(s, encoding="utf-8")
