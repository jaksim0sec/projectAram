"""RUNTIME-001/T7: Kanana-2-3B tokenizer validation and minimal LoRA preparation.

Not persona training and not an approval. `--tokenizer-check` downloads only the pinned
tokenizer files. `--dry-run` builds the pinned architecture on the meta device (no weights)
and attaches the LoRA adapter to count parameters. `--train` (experimental LoRA,
owner-approved 2026-12-06 as distinct from formal data approval) is refused unless CUDA is
present, --allow-unreviewed is given and every dedup/leakage/sealed-test gate in manifest.json
is PASS. Validation and the sealed test are evaluated with identical metrics before and after
training; neither is used for tuning or checkpoint selection. All rows stay approved=false.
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
GEN_MAX_NEW_TOKENS = 256
# Fixed before any training run; not tuned on validation or the sealed test.
TRAIN = dict(epochs=1, learning_rate=1e-4, batch=1, grad_accum=8, seed=0, warmup_ratio=0.03)
GATES = ("counts", "audit_cross_check", "exact_cross_split_leakage", "near_dup_cross_split_leakage",
         "holdout_topic_leakage", "semantic_embedding_dedup")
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
    ap.add_argument("--experimental-approval", default="", help="owner decision reference for the experimental LoRA")
    ap.add_argument("--gen-limit", type=int, default=0, help="0 = all rows of each evaluation set")
    args = ap.parse_args()
    data = {s: rows(args.export / f"sft-{s}.{args.variant}.jsonl") for s in ("train", "validation")}
    sealed = args.export / "sft-test.sealed.jsonl"
    if sealed.exists():
        data["test"] = rows(sealed)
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


def check_gates(export):
    m = json.loads((export / "manifest.json").read_text())
    bad = {g: m["gates"].get(g) for g in GATES if m["gates"].get(g) != "PASS"}
    sealed = m.get("sealed_test", {}).get("gates", {})
    bad |= {"sealed." + g: v for g, v in sealed.items() if v != "PASS"}
    if not sealed:
        bad["sealed_test"] = "MISSING"
    if bad:
        raise SystemExit(f"dedup/leakage gates not PASS: {bad}")
    from hashlib import sha256
    files = {n: f["sha256"] for n, f in m["files"].items()} | {m["sealed_test"]["file"]["name"]: m["sealed_test"]["file"]["sha256"]}
    for name, digest in files.items():
        if sha256((export / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"{name} does not match manifest sha256")
    return m


def first_command(text):
    t = text.strip()
    return t.split(None, 1)[0] if t.startswith("@") else ""


def generate_eval(model, tok, rows, limit):
    import torch
    sel = rows if not limit else rows[:limit]
    exact = cmd = 0
    out = []
    model.eval()
    for r in sel:
        ids = tok.apply_chat_template(r["prompt"], tokenize=True, add_generation_prompt=True)
        x = torch.tensor([ids], device=model.device)
        with torch.inference_mode():
            g = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False,
                               max_new_tokens=GEN_MAX_NEW_TOKENS, pad_token_id=tok.pad_token_id)
        text = tok.decode(g[0, len(ids):], skip_special_tokens=True).strip()
        ref = r["completion"][0]["content"].strip()
        exact += text == ref
        cmd += first_command(text) == first_command(ref)
        out.append({"id": r["id"], "output": text})
    n = len(sel)
    return {"rows": n, "exact_match": exact / n, "first_command_match": cmd / n}, out


def train(data, args):
    import torch
    from transformers import AutoModelForCausalLM, Trainer, TrainingArguments, DataCollatorForSeq2Seq
    from peft import LoraConfig, get_peft_model
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required; CPU training of a 3B model is not attempted")
    if not args.allow_unreviewed or args.output is None or not args.experimental_approval:
        raise SystemExit("rows are unreviewed/unapproved: pass --allow-unreviewed, --experimental-approval and --output")
    if "test" not in data:
        raise SystemExit("sealed test rows missing")
    manifest = check_gates(args.export)
    args.output.mkdir(parents=True, exist_ok=False)
    tok = tokenizer()
    enc = {s: [encode_example(tok, r, MAX_LENGTH) for r in d] for s, d in data.items()}
    bf16 = torch.cuda.is_bf16_supported()
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, torch_dtype=torch.bfloat16 if bf16 else torch.float16,
                                                 device_map={"": 0}, trust_remote_code=False)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(**LORA))
    trainer = Trainer(model=model, args=TrainingArguments(output_dir=str(args.output / "trainer"), num_train_epochs=TRAIN["epochs"],
        per_device_train_batch_size=TRAIN["batch"], per_device_eval_batch_size=1, gradient_accumulation_steps=TRAIN["grad_accum"],
        gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False}, warmup_ratio=TRAIN["warmup_ratio"],
        learning_rate=TRAIN["learning_rate"], bf16=bf16, fp16=not bf16, report_to=[], save_strategy="no", eval_strategy="no",
        logging_steps=5, seed=TRAIN["seed"]),
        train_dataset=enc["train"], data_collator=DataCollatorForSeq2Seq(tok, label_pad_token_id=-100))
    evalsets = {"validation": enc["validation"], "test": enc["test"]}
    report = {"experimental_approval": args.experimental_approval, "formal_data_approval": False,
              "model": MODEL, "revision": REVISION, "lora": LORA, "train": TRAIN, "bf16": bf16,
              "manifest_files": manifest["files"], "sealed_test_file": manifest["sealed_test"]["file"],
              "rows": {s: len(d) for s, d in data.items()}}
    def evaluate(tag):
        model.config.use_cache = True
        res = {s: trainer.evaluate(eval_dataset=e, metric_key_prefix=s) for s, e in evalsets.items()}
        gens = {}
        for s in ("validation", "test"):
            res[s]["generation"], gens[s] = generate_eval(model, tok, data[s], args.gen_limit)
        model.config.use_cache = False
        (args.output / f"generations-{tag}.json").write_text(json.dumps(gens, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"P02_T7_EVAL_{tag.upper()} " + json.dumps(res), flush=True)
        return res
    report["before"] = evaluate("before")
    report["train_result"] = trainer.train().metrics
    report["after"] = evaluate("after")
    trainer.model.save_pretrained(args.output / "adapter")
    (args.output / "lora-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("P02_T7_LORA_DONE " + json.dumps({k: report[k] for k in ("before", "after", "train_result")}), flush=True)
    # Loss alone does not establish better route decisions or conversation quality.


if __name__ == "__main__":
    raise SystemExit(main())
