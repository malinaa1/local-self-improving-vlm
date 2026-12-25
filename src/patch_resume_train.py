from pathlib import Path
p = Path("src/train_loop_v3.py")
s = p.read_text(encoding="utf-8")
s = s.replace('from state import append_jsonl, append_log, read_control, read_jsonl, write_json', 'from state import append_jsonl, append_log, read_control, read_jsonl, write_json')
s = s.replace('''def run(args: argparse.Namespace) -> None:
    torch.manual_seed(SEED)
    random.seed(SEED)
    rows = load_dataset()
    train_rows = [r for r in rows if r.get("split") == "train"]
    val_rows = [r for r in rows if r.get("split") == "val"]
    test_rows = [r for r in rows if r.get("split") == "test"]
    eval_rows = balanced_eval_rows(val_rows, EVAL_SAMPLES) or val_rows
    consensus_rows = eval_rows[:EVAL_CONSENSUS_SAMPLES]
    intervention_rows = eval_rows[:EVAL_INTERVENTION_SAMPLES]
    append_log(f"starting v3 capability-expanded loop with {len(train_rows)} train / {len(val_rows)} val / {len(test_rows)} test rows")
    write_json(STATUS_V3_FILE, {"state": "loading_model", "round": 0, "message": "loading model", "hardware": snapshot()})
    model, processor = load_model_and_processor(MODEL_V3_DIR)
    append_log(f"v3 model loaded; trainable params: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}")

    best = {"quality": -1.0, "round": 0}
    start = time.time()
    for round_idx in range(1, args.rounds + 1):''', '''def run(args: argparse.Namespace) -> None:
    torch.manual_seed(SEED)
    random.seed(SEED)
    rows = load_dataset()
    train_rows = [r for r in rows if r.get("split") == "train"]
    val_rows = [r for r in rows if r.get("split") == "val"]
    test_rows = [r for r in rows if r.get("split") == "test"]
    eval_rows = balanced_eval_rows(val_rows, EVAL_SAMPLES) or val_rows
    consensus_rows = eval_rows[:EVAL_CONSENSUS_SAMPLES]
    intervention_rows = eval_rows[:EVAL_INTERVENTION_SAMPLES]
    previous_rounds = read_jsonl(ROUNDS_V3_FILE)
    previous_status = read_json(STATUS_V3_FILE) if STATUS_V3_FILE.exists() else {}
    resume_adapter = Path(args.resume_adapter) if args.resume_adapter else None
    if resume_adapter is None and previous_status.get("state") == "stopped_by_user":
        candidate = BEST_ADAPTER_V3_DIR
        if candidate.exists():
            resume_adapter = candidate
    best = previous_status.get("best") or {"quality": -1.0, "round": 0}
    start_round = max([int(r.get("round", 0)) for r in previous_rounds] or [0]) + 1 if resume_adapter else 1
    append_log(f"starting v3 capability-expanded loop with {len(train_rows)} train / {len(val_rows)} val / {len(test_rows)} test rows")
    write_json(STATUS_V3_FILE, {"state": "loading_model", "round": start_round - 1, "message": "loading model", "best": best, "hardware": snapshot()})
    model, processor = load_model_and_processor(MODEL_V3_DIR, adapter_dir=resume_adapter)
    append_log(f"v3 model loaded; trainable params: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}; resume_adapter={resume_adapter or 'fresh'}")

    start = time.time()
    for round_idx in range(start_round, start_round + args.rounds):''')
s = s.replace('        rows = load_dataset()', '        rows = load_dataset()')
# Add read_json import.
s = s.replace('from state import append_jsonl, append_log, read_control, read_jsonl, write_json', 'from state import append_jsonl, append_log, read_control, read_jsonl, read_json, write_json')
# Add argument.
s = s.replace('    parser.add_argument("--device", default="cuda")', '    parser.add_argument("--device", default="cuda")\n    parser.add_argument("--resume-adapter", default="")')
p.write_text(s, encoding="utf-8")
