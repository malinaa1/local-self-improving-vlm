from __future__ import annotations

import argparse
from pathlib import Path

import torch
from PIL import Image
from peft import PeftModel
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2_5_VLForConditionalGeneration

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "artifacts" / "base_model_v3"
ADAPTER = ROOT / "artifacts" / "best_adapter_v3"


def load_model(load_adapter: bool = True, adapter_dir: Path | None = None):
    processor = AutoProcessor.from_pretrained(str(BASE), trust_remote_code=True)
    quant = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
    )
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        str(BASE),
        quantization_config=quant,
        low_cpu_mem_usage=True,
        device_map={"": "cuda"},
        attn_implementation="sdpa",
    )
    if load_adapter:
        adapter_path = adapter_dir or ADAPTER
        model = PeftModel.from_pretrained(model, str(adapter_path), is_trainable=False)
    model.eval()
    return model, processor


def ask(model, processor, image_path: Path, question: str, max_new_tokens: int = 128) -> str:
    image = Image.open(image_path).convert("RGB")
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": question.strip()}]}]
    prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    enc = processor(text=[prompt], images=[image], return_tensors="pt", padding=True)
    enc = {k: v.to("cuda") for k, v in enc.items()}
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=processor.tokenizer.eos_token_id)
    return processor.tokenizer.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--adapter", default="", help="optional adapter directory; default loads the base model only")
    args = parser.parse_args()
    adapter_dir = Path(args.adapter) if args.adapter else None
    model, processor = load_model(load_adapter=adapter_dir is not None, adapter_dir=adapter_dir)
    print(ask(model, processor, Path(args.image), args.question, args.max_new_tokens))


if __name__ == "__main__":
    main()
