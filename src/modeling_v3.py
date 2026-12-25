from __future__ import annotations

from pathlib import Path

import torch
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

from config import DEVICE, MIXED_PRECISION, MODEL_V3_ID, USE_DORA


def load_model_and_processor(model_dir: Path, adapter_dir: Path | None = None):
    processor = AutoProcessor.from_pretrained(str(model_dir), trust_remote_code=True)
    compute_dtype = torch.bfloat16 if MIXED_PRECISION == "bfloat16" else torch.float16
    quant_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        str(model_dir),
        quantization_config=quant_config,
        low_cpu_mem_usage=True,
        device_map={"": DEVICE} if DEVICE == "cuda" else None,
        attn_implementation="sdpa",
    )
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    if adapter_dir is None:
        lora = LoraConfig(
            r=24,
            lora_alpha=48,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )
        lora.use_dora = USE_DORA
        model = get_peft_model(model, lora)
    else:
        model = PeftModel.from_pretrained(model, str(adapter_dir), is_trainable=True)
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
