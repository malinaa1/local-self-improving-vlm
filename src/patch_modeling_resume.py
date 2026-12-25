from pathlib import Path
p = Path("src/modeling_v3.py")
s = p.read_text(encoding="utf-8")
s = s.replace("from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training", "from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training")
s = s.replace('''    if adapter_dir is None:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
        lora = LoraConfig(''', '''    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    if adapter_dir is None:
        lora = LoraConfig(''')
s = s.replace('''        model = get_peft_model(model, lora)
        model.config.use_cache = False
        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()
    return model, processor''', '''        model = get_peft_model(model, lora)
    else:
        model = PeftModel.from_pretrained(model, str(adapter_dir), is_trainable=True)
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    return model, processor''')
p.write_text(s, encoding="utf-8")
