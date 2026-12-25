from pathlib import Path
s = Path("src/train_loop_v2.py").read_text(encoding="utf-8")
repls = {
    "ADAPTER_V2_DIR": "ADAPTER_V3_DIR",
    "BEST_ADAPTER_V2_DIR": "BEST_ADAPTER_V3_DIR",
    "DATASET_V2_FILE": "DATASET_V3_FILE",
    "HARD_V2_FILE": "HARD_V3_FILE",
    "METRICS_V2_FILE": "METRICS_V3_FILE",
    "ROUNDS_V2_FILE": "ROUNDS_V3_FILE",
    "STATUS_V2_FILE": "STATUS_V3_FILE",
    "from modeling import": "from modeling_v3 import",
    "from lessons import load_action_weights, summarize_round": "from lessons_v3 import load_action_weights, summarize_round",
    "dataset_v2 missing; run data_gen_v2.py first": "dataset_v3 missing; run data_gen_v3.py first",
    '"type": "round_v2"': '"type": "round_v3"',
    "final_test_v2.json": "final_test_v3.json",
    "starting v2 research-informed loop": "starting v3 capability-expanded loop",
    "v2 model loaded": "v3 model loaded",
    "v2 train micro": "v3 train micro",
    "v2 control signal": "v3 control signal",
    "v2 round": "v3 round",
    "v2 duration limit": "v3 duration limit",
    "v2 final test": "v3 final test",
    "v2 completed": "v3 completed",
    "restore_adapter(model, BEST_ADAPTER_V2_DIR)": "restore_adapter(model, BEST_ADAPTER_V3_DIR)",
    "save_adapter(model, processor, BEST_ADAPTER_V2_DIR)": "save_adapter(model, processor, BEST_ADAPTER_V3_DIR)",
    "save_adapter(model, processor, ADAPTER_V2_DIR / f\"round_{round_idx:03d}\")": "save_adapter(model, processor, ADAPTER_V3_DIR / f\"round_{round_idx:03d}\")",
}
for a,b in repls.items():
    s = s.replace(a,b)
s = s.replace(
    '    action_weights = load_action_weights()\n',
    '    action_weights = load_action_weights()\n    weak_caps = action_weights.get("capability", {})\n    intervention_caps = action_weights.get("visual_intervention", {})\n',
)
s = s.replace(
    '        if action_weights.get("visual_intervention", 0) > 0 and row.get("source") == "rulezero_synthetic":\n            weight += action_weights["visual_intervention"]\n',
    '        weight += weak_caps.get(row.get("capability"), 0.0)\n        if row.get("capability") in intervention_caps and row.get("source") in {"rulezero_synthetic", "capability_benchmark"}:\n            weight += intervention_caps[row.get("capability")]\n',
)
Path("src/train_loop_v3.py").write_text(s, encoding="utf-8")
