"""Optional small LoRA experiment on synthetic protocol data, not persona training.

Persistence: periodic full Trainer checkpoints (every SAVE_STEPS optimizer steps, two verified
generations kept, sha256 completion seal), explicit --resume guarded by run identity, corrupt or
partial checkpoints moved to trainer/quarantine (never deleted), no silent restart from step 0.
Training refuses to start unless the output is on a mounted durable root (Colab: Google Drive).
"""
import argparse
import json
import os
import shutil
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from .protocol_data import example_rows
from .store import require


def encode_example(tokenizer, row, max_length):
    prompt = tokenizer.apply_chat_template(row["prompt"], tokenize=True, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(row["prompt"] + row["completion"], tokenize=True, add_generation_prompt=False)
    require(full[:len(prompt)] == prompt and len(full) > len(prompt), "chat template has no stable completion boundary")
    require(len(full) <= max_length, "protocol example exceeds max_length; do not truncate its route")
    return {"input_ids": full, "attention_mask": [1] * len(full), "labels": [-100] * len(prompt) + full[len(prompt):]}


LORA = dict(r=8, lora_alpha=16, lora_dropout=0.05, bias="none",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM")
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
            print(f"PROTOCOL_SFT_QUARANTINED {p.name} -> {QUARANTINE}/{p.name}.{n}", flush=True)
    return sorted(valid, key=lambda p: int(p.name.removeprefix("checkpoint-")))


def cached_stage(path, compute):
    if path.exists():
        return read_json(path)
    value = compute()
    atomic_json(path, value)
    return value


def train(model_name, output_dir, *, max_length=4096, steps=12, resume=False, allow_restart_from_scratch=False):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, Trainer, TrainingArguments, DataCollatorForSeq2Seq
    from transformers import TrainerCallback
    from peft import LoraConfig, get_peft_model
    from peft.utils.save_and_load import load_peft_weights, set_peft_model_state_dict
    require(torch.cuda.is_available(), "CUDA is required for this optional experiment")
    require(1 <= steps <= 100 and 256 <= max_length <= 8192, "invalid trial budget")
    output = Path(output_dir)
    require_durable_output(output)
    identity = {
        "schema": 1, "entry": "aram_runtime.protocol_sft", "model": model_name, "lora": LORA,
        "max_length": max_length, "steps": steps, "batch": 1, "grad_accum": 4, "learning_rate": 1e-4, "fp16": True,
        "save_steps": SAVE_STEPS, "keep_checkpoints": KEEP_CHECKPOINTS,
        "gpu": torch.cuda.get_device_name(0), "torch": str(torch.__version__), "cuda": torch.version.cuda,
        "packages": {n: version(n) for n in ("transformers", "tokenizers", "peft", "accelerate")},
        "protocol_sft_sha256": digest(Path(__file__)),
    }
    open_run(output, identity, resume)
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=False)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    train_data = [encode_example(tokenizer, row, max_length) for row in example_rows("train")]
    eval_data = [encode_example(tokenizer, row, max_length) for row in example_rows("validation")]
    model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float16, device_map={"": 0}, trust_remote_code=False)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(**LORA))
    trainer_dir = output / "trainer"
    trainer = Trainer(model=model, args=TrainingArguments(output_dir=str(trainer_dir), max_steps=steps,
        per_device_train_batch_size=1, per_device_eval_batch_size=1, gradient_accumulation_steps=4,
        gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
        learning_rate=1e-4, fp16=True, report_to=[], save_strategy="steps", save_steps=SAVE_STEPS,
        save_total_limit=None, save_only_model=False, logging_steps=1),
        train_dataset=train_data, eval_dataset=eval_data,
        data_collator=DataCollatorForSeq2Seq(tokenizer, label_pad_token_id=-100))
    require_checkpointing(trainer.args)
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
    valid = checkpoints(trainer_dir, needs_scaler, discard_invalid=resume)
    quarantined = sorted(p.name for p in (trainer_dir / QUARANTINE).iterdir()) if (trainer_dir / QUARANTINE).is_dir() else []
    done = output / "training-complete.json"
    if not valid and quarantined and not done.exists() and not allow_restart_from_scratch:
        # Earlier progress exists but none of it verifies: never silently restart from step 0.
        raise SystemExit(f"no verified checkpoint to resume; unverifiable ones kept in {trainer_dir / QUARANTINE}: "
                         f"{quarantined}. Restarting from step 0 needs --allow-restart-from-scratch")
    report = {"run_identity": identity}

    def evaluate(tag):
        res = cached_stage(output / f"{tag}-eval.json", lambda: trainer.evaluate())
        print(f"{tag}: {res}", flush=True)
        return res

    report["before"] = evaluate("before")
    adapter = output / "adapter"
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
        print("PROTOCOL_SFT_RESUME " + str(resume_path), flush=True)
        finished = bool(resume_path) and read_json(Path(resume_path) / "trainer_state.json")["global_step"] >= steps
        if finished:
            # Training had completed; it was interrupted before the final adapter was sealed. HF would run one
            # more optimizer step (lr 0) if resumed here, so restore the adapter from the final checkpoint instead.
            set_peft_model_state_dict(model, load_peft_weights(resume_path, device=str(model.device)))
            report["train_result"] = {"scope": "training already complete at " + Path(resume_path).name
                                      + "; not re-run; train_loss/runtime partial (unavailable)"}
            report["train_log_history"] = read_json(Path(resume_path) / "trainer_state.json")["log_history"]
        else:
            report["train_result"] = trainer.train(resume_from_checkpoint=resume_path).metrics
            if resume_path:
                # HF train_loss/runtime after a resume cover only this process's steps (divided by all steps).
                report["train_result"]["scope"] = "resumed from " + Path(resume_path).name + "; train_loss/runtime partial"
            report["train_log_history"] = trainer.state.log_history
        # A final adapter interrupted mid-write has no training-complete.json: set it aside, do not delete.
        if adapter.exists() and any(adapter.iterdir()):
            stash = output / "incomplete-adapter"
            n = 0
            while (output / f"incomplete-adapter.{n}").exists():
                n += 1
            stash = output / f"incomplete-adapter.{n}"
            os.replace(adapter, stash)
            print(f"PROTOCOL_SFT_QUARANTINED adapter -> {stash.name}", flush=True)
        trainer.model.save_pretrained(adapter)
        seal_files(adapter)
        if not sealed_files_valid(adapter):
            raise RuntimeError("final adapter verification failed")
        # Legacy location: adapter + tokenizer files directly in the output directory (as before this change).
        trainer.model.save_pretrained(output)
        tokenizer.save_pretrained(output)
        atomic_json(done, {"metrics": report["train_result"], "adapter_files": read_json(adapter / SEAL),
                           "log_history": report["train_log_history"]})
    report["after"] = evaluate("after")
    atomic_json(output / "protocol-sft-report.json", report)
    print("PROTOCOL_SFT_DONE " + json.dumps({k: report[k] for k in ("before", "after", "train_result")}), flush=True)
    # Loss alone does not establish better route decisions or conversation quality.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="explicit base model or local path")
    parser.add_argument("--output", required=True, help="experiment directory on a mounted durable root (Colab Drive)")
    parser.add_argument("--max-length", type=int, default=4096)
    parser.add_argument("--steps", type=int, default=12)
    parser.add_argument("--resume", action="store_true", help="resume only a matching run; recover the newest complete checkpoint")
    parser.add_argument("--allow-restart-from-scratch", action="store_true",
                        help="owner-approved: retrain from step 0 when checkpoints exist but none verifies")
    args = parser.parse_args()
    train(args.model, args.output, max_length=args.max_length, steps=args.steps, resume=args.resume,
          allow_restart_from_scratch=args.allow_restart_from_scratch)
