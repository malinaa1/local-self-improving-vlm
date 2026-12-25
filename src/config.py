from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RUNS_DIR = ROOT / "runs"
ARTIFACTS_DIR = ROOT / "artifacts"
MODEL_DIR = ARTIFACTS_DIR / "base_model"
ADAPTER_DIR = ARTIFACTS_DIR / "adapters"
BEST_ADAPTER_DIR = ARTIFACTS_DIR / "best_adapter"
ADAPTER_V2_DIR = ARTIFACTS_DIR / "adapters_v2"
BEST_ADAPTER_V2_DIR = ARTIFACTS_DIR / "best_adapter_v2"
LOG_FILE = RUNS_DIR / "log.txt"
STATUS_FILE = RUNS_DIR / "status.json"
CONTROL_FILE = RUNS_DIR / "control.json"
METRICS_FILE = RUNS_DIR / "metrics.jsonl"
ROUNDS_FILE = RUNS_DIR / "rounds.jsonl"
HARD_EXAMPLES_FILE = RUNS_DIR / "hard_examples.jsonl"
DATASET_FILE = DATA_DIR / "dataset.jsonl"
DATASET_V2_FILE = DATA_DIR / "dataset_v2.jsonl"
STATUS_V2_FILE = RUNS_DIR / "status_v2.json"
METRICS_V2_FILE = RUNS_DIR / "metrics_v2.jsonl"
ROUNDS_V2_FILE = RUNS_DIR / "rounds_v2.jsonl"
HARD_V2_FILE = RUNS_DIR / "hard_v2.jsonl"
RESEARCH_SOURCES_FILE = DATA_DIR / "research_sources.jsonl"
EXTERNAL_MANIFEST_FILE = DATA_DIR / "external" / "twemoji_manifest.jsonl"

for _p in (DATA_DIR, RUNS_DIR, ARTIFACTS_DIR, MODEL_DIR, ADAPTER_DIR, BEST_ADAPTER_DIR, ADAPTER_V2_DIR, BEST_ADAPTER_V2_DIR):
    _p.mkdir(parents=True, exist_ok=True)

MODEL_ID = os.getenv("MODEL_ID", "Qwen/Qwen2-VL-2B-Instruct")
HF_ENDPOINT = os.getenv("HF_ENDPOINT", "https://hf-mirror.com")
DEVICE = os.getenv("DEVICE", "cuda")
MIXED_PRECISION = os.getenv("MIXED_PRECISION", "bfloat16")

TRAIN_BATCH_SIZE = int(os.getenv("TRAIN_BATCH_SIZE", "1"))
GRADIENT_ACCUMULATION_STEPS = int(os.getenv("GRADIENT_ACCUMULATION_STEPS", "8"))
LEARNING_RATE = float(os.getenv("LEARNING_RATE", "1e-4"))
LEARNING_RATE_A = float(os.getenv("LEARNING_RATE_A", "5e-5"))
LEARNING_RATE_B = float(os.getenv("LEARNING_RATE_B", "2e-4"))
WARMUP_RATIO = float(os.getenv("WARMUP_RATIO", "0.03"))
MAX_STEPS_PER_ROUND = int(os.getenv("MAX_STEPS_PER_ROUND", "18"))
ROUNDS = int(os.getenv("ROUNDS", "24"))
EVAL_SAMPLES = int(os.getenv("EVAL_SAMPLES", "24"))
REVIEW_SAMPLES = int(os.getenv("REVIEW_SAMPLES", "4"))
REGRESSION_TOLERANCE = float(os.getenv("REGRESSION_TOLERANCE", "0.02"))
LOG_EVERY = int(os.getenv("LOG_EVERY", "1"))
SAVE_EVERY_ROUND = int(os.getenv("SAVE_EVERY_ROUND", "1"))
SEED = int(os.getenv("SEED", "42"))
DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "7860"))
USE_DORA = os.getenv("USE_DORA", "0") == "1"
EVAL_CONSENSUS_SAMPLES = int(os.getenv("EVAL_CONSENSUS_SAMPLES", "6"))
EVAL_INTERVENTION_SAMPLES = int(os.getenv("EVAL_INTERVENTION_SAMPLES", "12"))

# Research-enhanced v3
MODEL_V3_ID = os.getenv("MODEL_V3_ID", "Qwen/Qwen2.5-VL-3B-Instruct")
MODEL_V3_DIR = ARTIFACTS_DIR / "base_model_v3"
DATASET_V3_FILE = Path(os.getenv("DATASET_V3_FILE", str(DATA_DIR / "dataset_v3.jsonl")))
ADAPTER_V3_DIR = Path(os.getenv("ADAPTER_V3_DIR", str(ARTIFACTS_DIR / "adapters_v3")))
BEST_ADAPTER_V3_DIR = Path(os.getenv("BEST_ADAPTER_V3_DIR", str(ARTIFACTS_DIR / "best_adapter_v3")))
STATUS_V3_FILE = Path(os.getenv("STATUS_V3_FILE", str(RUNS_DIR / "status_v3.json")))
METRICS_V3_FILE = Path(os.getenv("METRICS_V3_FILE", str(RUNS_DIR / "metrics_v3.jsonl")))
ROUNDS_V3_FILE = Path(os.getenv("ROUNDS_V3_FILE", str(RUNS_DIR / "rounds_v3.jsonl")))
HARD_V3_FILE = Path(os.getenv("HARD_V3_FILE", str(RUNS_DIR / "hard_v3.jsonl")))
LESSONS_V3_FILE = Path(os.getenv("LESSONS_V3_FILE", str(RUNS_DIR / "lessons_v3.jsonl")))
FINAL_TEST_V3_FILE = Path(os.getenv("FINAL_TEST_V3_FILE", str(RUNS_DIR / "final_test_v3.json")))
for _p in (MODEL_V3_DIR, ADAPTER_V3_DIR, BEST_ADAPTER_V3_DIR):
    _p.mkdir(parents=True, exist_ok=True)
