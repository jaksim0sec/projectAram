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
import os
import shutil
import sys
from hashlib import sha256
from importlib.metadata import version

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
    ap.add_argument("--resume", action="store_true", help="resume only a matching run; recover the newest complete checkpoint")
    ap.add_argument("--allow-restart-from-scratch", action="store_true",
                    help="owner-approved: retrain from step 0 when checkpoints exist but none verifies")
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



# Persistence is independent of training/evaluation policy.
SAVE_STEPS = 5
KEEP_CHECKPOINTS = 2
SEAL = "complete-files.json"
QUARANTINE = "quarantine"
# Training state must live on storage that survives the runtime (Colab: mounted Google Drive).
# ARAM_DURABLE_OUTPUT_ROOT names another durable root (e.g. the CPU fault-injection harness).
DRIVE_MOUNT = Path("/content/drive")


def require_durable_output(output):
    """Refuse before any work if the run directory is not under a mounted durable root."""
    env = os.environ.get("ARAM_DURABLE_OUTPUT_ROOT")
    root = Path(env) if env else DRIVE_MOUNT / "MyDrive"
    mounted = root.is_dir() if env else (os.path.ismount(DRIVE_MOUNT) and root.is_dir())
    target = Path(os.path.realpath(output))
    if not mounted or not target.is_relative_to(os.path.realpath(root)):
        raise SystemExit(f"output {output} is not under a mounted durable root ({root}); "
                         "checkpoints there would not survive a runtime reset")


def require_checkpointing(training_args):
    """Refuse if periodic checkpointing is disabled or differs from the verified policy."""
    if (training_args.save_strategy != "steps" or training_args.save_steps != SAVE_STEPS or SAVE_STEPS < 1
            or training_args.save_total_limit is not None or training_args.save_only_model):
        raise SystemExit("periodic full-state checkpointing is disabled or changed; refusing to train")


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def atomic_json(path, value):
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def open_run(path, identity, resume):
    path.mkdir(parents=True, exist_ok=resume)
    marker = path / "run-identity.json"
    if marker.exists():
        if not resume or read_json(marker) != identity:
            raise SystemExit("run identity mismatch: use a new output directory")
    elif any(p.name != "run-identity.json.tmp" for p in path.iterdir()):
        raise SystemExit("unidentified nonempty output: use a new directory")
    else:
        atomic_json(marker, identity)


def file_hashes(path):
    return {p.relative_to(path).as_posix(): digest(p)
            for p in sorted(path.rglob("*")) if p.is_file() and p.name != SEAL}


def seal_files(path):
    atomic_json(path / SEAL, file_hashes(path))


def sealed_files_valid(path):
    try:
        hashes = read_json(path / SEAL)
        return bool(hashes) and hashes == file_hashes(path)
    except (OSError, ValueError, TypeError):
        return False


def checkpoint_valid(path, needs_scaler):
    try:
        step = int(path.name.removeprefix("checkpoint-"))
        required = {"adapter_config.json", "optimizer.pt", "scheduler.pt", "rng_state.pth", "trainer_state.json"}
        if needs_scaler:
            required.add("scaler.pt")
        names = {p.name for p in path.iterdir() if p.is_file()}
        return (required <= names and bool(names & {"adapter_model.safetensors", "adapter_model.bin"})
                and read_json(path / "trainer_state.json")["global_step"] == step
                and sealed_files_valid(path))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def checkpoints(root, needs_scaler, discard_invalid=False):
    if not root.exists():
        return []
    valid = []
    for p in root.glob("checkpoint-*"):
        if not p.is_dir() or not p.name.removeprefix("checkpoint-").isdigit():
            continue
        if checkpoint_valid(p, needs_scaler):
            valid.append(p)
        elif discard_invalid:
            # A partial write can collide with a subsequent save at the same step. Move it aside;
            # never delete it, so a wrongly rejected checkpoint stays recoverable.
            (root / QUARANTINE).mkdir(exist_ok=True)
            n = 0
            while (root / QUARANTINE / f"{p.name}.{n}").exists():
                n += 1
            os.replace(p, root / QUARANTINE / f"{p.name}.{n}")
            print(f"P02_T7_QUARANTINED {p.name} -> {QUARANTINE}/{p.name}.{n}", flush=True)
    return sorted(valid, key=lambda p: int(p.name.removeprefix("checkpoint-")))


def cached_stage(path, compute):
    if path.exists():
        return read_json(path)
    value = compute()
    atomic_json(path, value)
    return value


def train(data, args):
    import torch
    from transformers import AutoModelForCausalLM, Trainer, TrainingArguments, DataCollatorForSeq2Seq
    from peft import LoraConfig, get_peft_model
    from peft.utils.save_and_load import load_peft_weights, set_peft_model_state_dict
    from transformers import TrainerCallback
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required; CPU training of a 3B model is not attempted")
    if not args.allow_unreviewed or args.output is None or not args.experimental_approval:
        raise SystemExit("rows are unreviewed/unapproved: pass --allow-unreviewed, --experimental-approval and --output")
    if "test" not in data:
        raise SystemExit("sealed test rows missing")
    manifest = check_gates(args.export)
    require_durable_output(args.output)
    bf16 = torch.cuda.is_bf16_supported()
    identity = {
        "schema": 1, "model": MODEL, "revision": REVISION, "lora": LORA, "train": TRAIN,
        "max_length": MAX_LENGTH, "gen_max_new_tokens": GEN_MAX_NEW_TOKENS,
        "variant": args.variant, "gen_limit": args.gen_limit, "bf16": bf16,
        "gpu": torch.cuda.get_device_name(0), "torch": str(torch.__version__),
        "cuda": torch.version.cuda,
        "packages": {n: version(n) for n in ("transformers", "tokenizers", "peft", "accelerate")},
        "manifest_sha256": digest(args.export / "manifest.json"),
        "trainer_sha256": digest(Path(__file__)),
        "protocol_sha256": digest(ROOT / "aram_runtime/protocol_sft.py"),
        "experimental_approval": args.experimental_approval,
    }
    open_run(args.output, identity, args.resume)
    tok = tokenizer()
    enc = {s: [encode_example(tok, r, MAX_LENGTH) for r in d] for s, d in data.items()}
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, torch_dtype=torch.bfloat16 if bf16 else torch.float16,
                                                 device_map={"": 0}, trust_remote_code=False)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(**LORA))
    trainer = Trainer(model=model, args=TrainingArguments(output_dir=str(args.output / "trainer"), num_train_epochs=TRAIN["epochs"],
        per_device_train_batch_size=TRAIN["batch"], per_device_eval_batch_size=1, gradient_accumulation_steps=TRAIN["grad_accum"],
        gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False}, warmup_ratio=TRAIN["warmup_ratio"],
        learning_rate=TRAIN["learning_rate"], bf16=bf16, fp16=not bf16, report_to=[], save_strategy="steps", save_steps=SAVE_STEPS, save_total_limit=None,
        save_only_model=False, eval_strategy="no",
        logging_steps=5, seed=TRAIN["seed"]),
        train_dataset=enc["train"], data_collator=DataCollatorForSeq2Seq(tok, label_pad_token_id=-100))
    require_checkpointing(trainer.args)
    trainer_dir = args.output / "trainer"
    needs_scaler = trainer.accelerator.scaler is not None

    class DurableCheckpoint(TrainerCallback):
        def on_save(self, training_args, state, control, **kwargs):
            path = trainer_dir / f"checkpoint-{state.global_step}"
            seal_files(path)
            if not checkpoint_valid(path, needs_scaler):
                raise RuntimeError(f"incomplete checkpoint: {path}")
            # Rotate only after the new checkpoint is fully verified.
            for old in checkpoints(trainer_dir, needs_scaler)[:-KEEP_CHECKPOINTS]:
                shutil.rmtree(old)
            return control

    trainer.add_callback(DurableCheckpoint())
    valid = checkpoints(trainer_dir, needs_scaler, discard_invalid=args.resume)
    quarantined = sorted(p.name for p in (trainer_dir / QUARANTINE).iterdir()) if (trainer_dir / QUARANTINE).is_dir() else []
    if (not valid and quarantined and not (args.output / "training-complete.json").exists()
            and not args.allow_restart_from_scratch):
        # Earlier progress exists but none of it verifies: never silently restart from step 0.
        raise SystemExit(f"no verified checkpoint to resume; unverifiable ones kept in {trainer_dir / QUARANTINE}: "
                         f"{quarantined}. Restarting from step 0 needs --allow-restart-from-scratch")
    evalsets = {"validation": enc["validation"], "test": enc["test"]}
    report = {"experimental_approval": args.experimental_approval, "formal_data_approval": False,
              "model": MODEL, "revision": REVISION, "lora": LORA, "train": TRAIN, "bf16": bf16,
              "manifest_files": manifest["files"], "sealed_test_file": manifest["sealed_test"]["file"],
              "rows": {s: len(d) for s, d in data.items()}}
    report["run_identity"] = identity
    def evaluate(tag):
        model.config.use_cache = True
        try:
            # Preserve the original evaluation order and generation settings.
            res = {s: cached_stage(args.output / f"{tag}-{s}-loss.json",
                                   lambda s=s, e=e: trainer.evaluate(eval_dataset=e, metric_key_prefix=s))
                   for s, e in evalsets.items()}
            gens = {}
            for s in ("validation", "test"):
                stage = cached_stage(args.output / f"{tag}-{s}-generation.json",
                                     lambda s=s: dict(zip(("metrics", "generations"),
                                                          generate_eval(model, tok, data[s], args.gen_limit))))
                res[s]["generation"], gens[s] = stage["metrics"], stage["generations"]
            atomic_json(args.output / f"generations-{tag}.json", gens)
            print(f"P02_T7_EVAL_{tag.upper()} " + json.dumps(res), flush=True)
            return res
        finally:
            model.config.use_cache = False

    done = args.output / "training-complete.json"
    adapter = args.output / "adapter"
    # No partial post-training evaluation may be reused against different weights.
    if not done.exists() and any(args.output.glob("after-*.json")):
        raise SystemExit("post-training results without training marker; use a new output directory")
    report["before"] = evaluate("before")
    atomic_json(args.output / "baseline-report.json", report)
    if done.exists():
        if not sealed_files_valid(adapter):
            raise SystemExit("completed adapter missing or corrupt; preserve evidence and use a new output directory")
        completed = read_json(done)
        if completed["adapter_files"] != read_json(adapter / SEAL):
            raise SystemExit("adapter identity mismatch")
        set_peft_model_state_dict(model, load_peft_weights(str(adapter), device=str(model.device)))
        report["train_result"] = completed["metrics"]
        report["train_log_history"] = completed.get("log_history")
    else:
        resume_path = str(valid[-1]) if valid else None
        print("P02_T7_RESUME " + str(resume_path), flush=True)
        report["train_result"] = trainer.train(resume_from_checkpoint=resume_path).metrics
        if resume_path:
            # HF train_loss/runtime after a resume cover only this process's steps (divided by all steps).
            report["train_result"]["scope"] = "resumed from " + Path(resume_path).name + "; train_loss/runtime partial"
        report["train_log_history"] = trainer.state.log_history
        if adapter.exists():
            shutil.rmtree(adapter)
        trainer.model.save_pretrained(adapter)
        seal_files(adapter)
        if not sealed_files_valid(adapter):
            raise RuntimeError("final adapter verification failed")
        atomic_json(done, {"metrics": report["train_result"], "adapter_files": read_json(adapter / SEAL),
                           "log_history": report["train_log_history"]})
    report["after"] = evaluate("after")
    atomic_json(args.output / "lora-report.json", report)
    print("P02_T7_LORA_DONE " + json.dumps({k: report[k] for k in ("before", "after", "train_result")}), flush=True)
    # Loss alone does not establish better route decisions or conversation quality.


if __name__ == "__main__":
    raise SystemExit(main())
