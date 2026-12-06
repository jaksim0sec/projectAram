"""RUNTIME-001/T7: Kanana-2-3B tokenizer validation and minimal LoRA preparation.

Not persona training and not an approval. `--tokenizer-check` downloads only the pinned
tokenizer files. `--dry-run` builds the pinned architecture on the meta device (no weights)
and attaches the LoRA adapter to count parameters. `--train` is refused unless CUDA is
present and --allow-unreviewed is given, because all P02-R2 rows are unreviewed/unapproved.
"""
from pathlib import Path
from statistics import mean, median
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from aram_runtime.protocol_sft import encode_example

MODEL = "kakaocorp/kanana-2-3b-instruct"
REVISION = "6a5d7889964c4c590299d16e309eabab1f73f8a9"
MAX_LENGTH = 4096
LORA = dict(r=8, lora_alpha=16, lora_dropout=0.05, bias="none",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM")
SPECIAL = ("<|im_start|>", "<|im_end|>", "<|begin_of_text|>", "<|end_of_text|>", "<think>", "</think>")


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def tokenizer():
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "right"
    return tok


def check(tok, data):
    ok, failures, prompt_len, comp_len, full_len, special_hits, roundtrip_fail = 0, [], [], [], [], 0, 0
    for row in data:
        if row["review"]["approved"] is not False:
            raise ValueError("unexpected approval flag in unreviewed export")
        text = "".join(m["content"] for m in row["prompt"] + row["completion"])
        special_hits += any(s in text for s in SPECIAL)
        try:
            enc = encode_example(tok, row, MAX_LENGTH)
        except Exception as exc:
            failures.append({"id": row["id"], "error": str(exc)})
            continue
        ok += 1
        n_prompt = sum(1 for x in enc["labels"] if x == -100)
        prompt_len.append(n_prompt)
        comp_len.append(len(enc["input_ids"]) - n_prompt)
        full_len.append(len(enc["input_ids"]))
        content = row["completion"][0]["content"]
        ids = tok.encode(content, add_special_tokens=False)
        roundtrip_fail += tok.decode(ids) != content
    stat = lambda v: {"min": min(v), "median": median(v), "mean": round(mean(v), 1), "max": max(v), "sum": sum(v)} if v else None
    return {"rows": len(data), "encoded": ok, "failures": failures, "prompt_tokens": stat(prompt_len),
            "completion_label_tokens": stat(comp_len), "full_tokens": stat(full_len),
            "over_max_length": sum(1 for f in failures if "max_length" in f["error"]),
            "special_token_strings_in_content": special_hits, "completion_roundtrip_mismatch": roundtrip_fail}


def dry_run():
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM
    from peft import LoraConfig, get_peft_model
    config = AutoConfig.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(config, trust_remote_code=False)
    total = sum(p.numel() for p in model.parameters())
    model = get_peft_model(model, LoraConfig(**LORA))
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return {"model": MODEL, "revision": REVISION, "architecture": config.architectures, "base_params": total,
            "lora": LORA, "lora_trainable_params": trainable, "weights_loaded": False, "torch": torch.__version__,
            "bf16_weight_bytes_estimate": total * 2}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("export", type=Path, help="t7_export.py output directory")
    ap.add_argument("--variant", choices=("all", "dedup"), default="dedup")
    ap.add_argument("--tokenizer-check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--train", action="store_true")
    ap.add_argument("--allow-unreviewed", action="store_true")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--steps", type=int, default=12)
    args = ap.parse_args()
    data = {s: rows(args.export / f"sft-{s}.{args.variant}.jsonl") for s in ("train", "validation")}
    report = {"variant": args.variant, "max_length": MAX_LENGTH}
    if args.tokenizer_check:
        import transformers, tokenizers
        tok = tokenizer()
        report["tokenizer"] = {"model": MODEL, "revision": REVISION, "class": type(tok).__name__,
                               "vocab": len(tok), "eos": tok.eos_token, "pad": tok.pad_token,
                               "transformers": transformers.__version__, "tokenizers": tokenizers.__version__,
                               **{s: check(tok, d) for s, d in data.items()}}
    if args.dry_run:
        report["lora_dry_run"] = dry_run()
    print("P02_T7_LORA " + json.dumps(report, ensure_ascii=False), flush=True)
    if args.train:
        train(data, args)
    failed = args.tokenizer_check and any(report["tokenizer"][s]["failures"] for s in data)
    return int(bool(failed))


def train(data, args):
    import torch
    from transformers import AutoModelForCausalLM, Trainer, TrainingArguments, DataCollatorForSeq2Seq
    from peft import LoraConfig, get_peft_model
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required; CPU training of a 3B model is not attempted")
    if not args.allow_unreviewed or args.output is None:
        raise SystemExit("all rows are unreviewed/unapproved: pass --allow-unreviewed and --output explicitly")
    if not 1 <= args.steps <= 100:
        raise SystemExit("invalid trial budget")
    tok = tokenizer()
    enc = {s: [encode_example(tok, r, MAX_LENGTH) for r in d] for s, d in data.items()}
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, torch_dtype=torch.bfloat16,
                                                 device_map={"": 0}, trust_remote_code=False)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(**LORA))
    trainer = Trainer(model=model, args=TrainingArguments(output_dir=str(args.output), max_steps=args.steps,
        per_device_train_batch_size=1, per_device_eval_batch_size=1, gradient_accumulation_steps=4,
        gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
        learning_rate=1e-4, bf16=True, report_to=[], save_strategy="no", logging_steps=1, seed=0),
        train_dataset=enc["train"], eval_dataset=enc["validation"],
        data_collator=DataCollatorForSeq2Seq(tok, label_pad_token_id=-100))
    print("P02_T7_EVAL_BEFORE " + json.dumps(trainer.evaluate()), flush=True)
    trainer.train()
    print("P02_T7_EVAL_AFTER " + json.dumps(trainer.evaluate()), flush=True)
    trainer.model.save_pretrained(args.output)
    # Loss alone does not establish better route decisions or conversation quality.


if __name__ == "__main__":
    raise SystemExit(main())
