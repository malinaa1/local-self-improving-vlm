from __future__ import annotations

from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration

from config import DEVICE, MIXED_PRECISION, MODEL_ID, USE_DORA


def load_model_and_processor(model_dir: Path, adapter_dir: Path | None = None):
    processor = AutoProcessor.from_pretrained(str(model_dir), trust_remote_code=True)
    dtype = torch.bfloat16 if MIXED_PRECISION == "bfloat16" else torch.float16
    model = Qwen2VLForConditionalGeneration.from_pretrained(
        str(model_dir),
        torch_dtype=dtype,
        low_cpu_mem_usage=True,
        attn_implementation="sdpa",
        device_map={"": DEVICE} if DEVICE == "cuda" else None,
    )
    if DEVICE != "cuda":
        model.to(DEVICE)

    if adapter_dir is None:
        lora = LoraConfig(
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )
        lora.use_dora = USE_DORA
        model = get_peft_model(model, lora)
        model.config.use_cache = False
        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()
    return model, processor


def save_adapter(model, processor, adapter_dir: Path) -> None:
    adapter_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(adapter_dir))
    processor.save_pretrained(str(adapter_dir))


def restore_adapter(model, adapter_dir: Path) -> None:
    from peft import set_peft_model_state_dict
    from peft.utils.save_and_load import load_peft_weights

    set_peft_model_state_dict(model, load_peft_weights(str(adapter_dir)))

