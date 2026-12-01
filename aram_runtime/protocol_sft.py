"""Optional small LoRA experiment on synthetic protocol data, not persona training."""
import argparse
from .protocol_data import example_rows
from .store import require


def encode_example(tokenizer, row, max_length):
    prompt = tokenizer.apply_chat_template(row["prompt"], tokenize=True, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(row["prompt"] + row["completion"], tokenize=True, add_generation_prompt=False)
    require(full[:len(prompt)] == prompt and len(full) > len(prompt), "chat template has no stable completion boundary")
    require(len(full) <= max_length, "protocol example exceeds max_length; do not truncate its route")
    return {"input_ids": full, "attention_mask": [1] * len(full), "labels": [-100] * len(prompt) + full[len(prompt):]}


def train(model_name, output_dir, *, max_length=4096, steps=12):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, Trainer, TrainingArguments, DataCollatorForSeq2Seq
    from peft import LoraConfig, get_peft_model
    require(torch.cuda.is_available(), "CUDA is required for this optional experiment")
    require(1 <= steps <= 100 and 256 <= max_length <= 8192, "invalid trial budget")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=False)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    train_data = [encode_example(tokenizer, row, max_length) for row in example_rows("train")]
    eval_data = [encode_example(tokenizer, row, max_length) for row in example_rows("validation")]
    model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float16, device_map={"": 0}, trust_remote_code=False)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, bias="none", target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM"))
    trainer = Trainer(model=model, args=TrainingArguments(output_dir=output_dir, max_steps=steps,
        per_device_train_batch_size=1, per_device_eval_batch_size=1, gradient_accumulation_steps=4,
        gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
        learning_rate=1e-4, fp16=True, report_to=[], save_strategy="no", logging_steps=1),
        train_dataset=train_data, eval_dataset=eval_data,
        data_collator=DataCollatorForSeq2Seq(tokenizer, label_pad_token_id=-100))
    print("before:", trainer.evaluate())
    trainer.train()
    print("after:", trainer.evaluate())
    trainer.model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    # Loss alone does not establish better route decisions or conversation quality.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="explicit base model or local path")
    parser.add_argument("--output", required=True, help="local experiment directory")
    parser.add_argument("--max-length", type=int, default=4096)
    parser.add_argument("--steps", type=int, default=12)
    args = parser.parse_args()
    train(args.model, args.output, max_length=args.max_length, steps=args.steps)
