"""Aram V2 experiment 1: reviewed runtime-export SFT, no corpus generator."""
import argparse
import json
import math
import os
import shutil
import signal
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace

from aram_chain import COGNITION_PROFILE, LEGACY_PROFILE, Generation, parse, manual, COMMANDS, require
from aram_chain import appraisal, episode, successor
from aram_chain.model import LocalTransformersAdapter, _escaped_messages, KANANA_REPOSITORY, KANANA_REFERENCE_REVISION
from aram_runtime import protocol_sft as durable

BASE = KANANA_REPOSITORY
REVISION = KANANA_REFERENCE_REVISION
ROLES = ("cognition", "appraisal", "relevance")
SCHEMA = "aram-v2-exp1-export-draft-1"
SUCCESSOR_SCHEMA = "aram-v2-cognition-export-v1"
ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = ("aram_chain/__init__.py", "aram_chain/model.py", "aram_chain/appraisal.py",
                 "aram_chain/episode.py", "aram_chain/experience.py", "aram_chain/dynamics.py",
                 "aram_chain/personal_state.py")

def fingerprint(profile=LEGACY_PROFILE):
    paths = RUNTIME_FILES + (("aram_chain/successor.py",) if profile == COGNITION_PROFILE else ())
    return {p: durable.digest(ROOT / p) for p in paths}

def rows(root, manifest, split):
    for shard in manifest["splits"][split]:
        path = (root / shard["path"]).resolve()
        require(path.is_relative_to(root) and path.is_file(), "invalid shard path")
        require(durable.digest(path) == shard["sha256"], "shard hash mismatch")
        n = 0
        with path.open(encoding="utf-8") as f:
            for line in f:
                n += 1
                yield json.loads(line)
        require(n == shard["rows"], "shard row count mismatch")

def check_row(row, *, fixture=False):
    profile = row.get("profile", LEGACY_PROFILE)
    roles = ROLES if profile == LEGACY_PROFILE else ("cognition",)
    require(profile in (LEGACY_PROFILE, COGNITION_PROFILE) and row["role"] in roles,
            "unreviewed or unknown role")
    review = "fixture_only" if fixture and profile == COGNITION_PROFILE else "accepted"
    require(row["review"] == review, "unreviewed or unknown role")
    require(all(isinstance(row[k], str) and row[k] for k in ("id", "family", "replay_sha256")), "missing lineage")
    require(len(row["replay_sha256"]) == 64 and all(c in "0123456789abcdef" for c in row["replay_sha256"]), "invalid replay hash")
    m = row["messages"]
    require(isinstance(m, list) and len(m) == 2 and [x["role"] for x in m] == ["system", "user"]
            and all(set(x) == {"role", "content"} and isinstance(x["content"], str) for x in m), "not a runtime ticket")
    target = row["target"]
    require(isinstance(target, str) and bool(target.strip()), "empty target")
    if row["role"] == "cognition":
        commands = row["commands"]
        allowed = set(COMMANDS) | ({"note"} if profile == COGNITION_PROFILE else set())
        require(isinstance(commands, list) and len(commands) == len(set(commands))
                and set(commands) <= allowed, "invalid capability list")
        if profile == COGNITION_PROFILE:
            require(row.get("encoding") == successor.ENCODING, "cognition encoding version mismatch")
            require(m[0]["content"] == successor.manual(commands), "runtime manual mismatch")
            fields = m[1]["content"].split("\n", 2)
            require(len(fields) == 3 and fields[0].startswith("H: ") and fields[1].startswith("V: "),
                    "missing cognition H/V")
            h, v = float(fields[0][3:]), float(fields[1][3:])
            require(math.isfinite(h) and -1 <= h <= 1 and math.isfinite(v)
                    and abs(v) <= 2 * successor.RATE, "invalid cognition H/V")
            successor.parse(Generation(target, True), commands)
        else:
            require(m[0]["content"] == manual(tuple(commands)), "runtime manual mismatch")
            parse(Generation(target, True), tuple(commands))
    else:
        role = row["role"]
        require(m[0]["content"] == (appraisal.SYSTEM if role == "appraisal" else episode.SYSTEM), "scoring prompt mismatch")
        body = json.loads(m[1]["content"])
        choices = body["choices"]
        labels = appraisal.KOREAN if role == "appraisal" else episode.LABELS
        symbols = tuple(row["symbols"])
        require(symbols in (("A","B","C","D"), ("1","2","3","4")) and
                (role != "relevance" or symbols == episode.SYMBOLS), "invalid score symbols")
        require(choices == dict(zip(symbols, labels)) or choices == dict(zip(symbols, reversed(labels))), "non-runtime mapping")
        require(target in choices and choices[target] == row["gold_label"], "score target mismatch")
        require(isinstance(row["pair_id"], str) and row["pair_id"], "missing counterbalance identity")
        if role == "appraisal":
            bundle = dict(body)
            del bundle["choices"]
            require(any(appraisal.messages_for(bundle, symbols, reverse)[0] == m for reverse in (False,True)), "noncanonical appraisal serialization")
        else:
            require(set(body) == {"current","episode","choices"}, "invalid relevance body")
            require(any(json.dumps({"current":body["current"],"episode":body["episode"],
                    "choices":dict(zip(reversed(symbols) if reverse else symbols, labels))},
                    ensure_ascii=False) == m[1]["content"] for reverse in (False,True)), "noncanonical relevance serialization")
    return row

def encode(adapter, row, limit, *, fixture=False):
    row = check_row(row, fixture=fixture)
    tok = adapter.tokenizer
    messages, target = row["messages"], row["target"]
    if row.get("profile") == COGNITION_PROFILE:
        return adapter.encode_completion(messages, target, limit)
    prefix = adapter.encode(messages)
    if row["role"] == "cognition":
        rendered = tok.apply_chat_template(_escaped_messages(messages, tok), tokenize=False,
                                           add_generation_prompt=True, thinking_mode="no_think")
        require(tok.encode(rendered, add_special_tokens=False) == prefix, "runtime prefix mismatch")
        full = tok.encode(rendered + target, add_special_tokens=False)
        require(full[:len(prefix)] == prefix, "unstable completion boundary")
        suffix = full[len(prefix):]
        require(suffix and not set(suffix) & (set(tok.all_special_ids) | set(adapter.eos)), "reserved completion token")
        require(tok.decode(suffix, skip_special_tokens=False, clean_up_tokenization_spaces=False) == target, "target decode mismatch")
        require(tok.eos_token_id in adapter.eos, "tokenizer EOS not accepted by runtime")
        suffix = suffix + [tok.eos_token_id]
        require(len(suffix) <= adapter.max_new_tokens, "runtime output budget exceeded")
    else:
        plan = adapter.label_plan(messages, tuple(row["symbols"]), allow_multi=True)
        suffix = plan["continuations"][target]
    require(len(prefix) + len(suffix) <= limit, "sequence too long; no truncation")
    return {"input_ids": prefix + suffix, "attention_mask": [1] * (len(prefix)+len(suffix)),
            "labels": [-100]*len(prefix) + suffix}

def inspect_export(root, manifest, adapter, limit):
    """Exact global checks on a disposable disk index, bounded SQLite page cache.

    The index is derived from immutable input shards, never a training checkpoint.
    A killed preflight can be restarted without changing any training state.
    """
    import sqlite3
    import tempfile
    profile = manifest.get("profile", LEGACY_PROFILE)
    profile_identity(manifest)
    if profile == COGNITION_PROFILE:
        roles = ("cognition",)
        require(manifest.get("encoding") == successor.ENCODING, "cognition encoding version mismatch")
        from training.aram_v2_production import check_adapter
        check_adapter({"dataset_id": "cognition-v1", "tokenizer_sha256": manifest.get("tokenizer_sha256")},
                      adapter)
    else:
        require(profile == LEGACY_PROFILE, "unknown runtime profile")
        roles = ROLES
    require(set(manifest["splits"]) == {"train","validation","sealed"}, "three disjoint splits required")
    require(manifest["review_status"] == "approved" and manifest["replay_status"] == "pass", "review/replay approval required")
    with tempfile.TemporaryDirectory(prefix="aram-exp1-index-") as temp:
        db = sqlite3.connect(str(Path(temp)/"global.sqlite"))
        try:
            db.executescript("""
                PRAGMA cache_size=-4096;
                PRAGMA temp_store=FILE;
                PRAGMA mmap_size=0;
                CREATE TABLE families (family TEXT PRIMARY KEY, split TEXT NOT NULL) WITHOUT ROWID;
                CREATE TABLE ids (id TEXT PRIMARY KEY) WITHOUT ROWID;
                CREATE TABLE examples (digest TEXT PRIMARY KEY) WITHOUT ROWID;
                CREATE TABLE pairs (split TEXT, role TEXT, pair_id TEXT, family TEXT, digest TEXT,
                    label TEXT, target TEXT, mapping TEXT, complete INTEGER NOT NULL,
                    PRIMARY KEY(split,role,pair_id)) WITHOUT ROWID;
            """)
            report={}
            for split in ("train","validation","sealed"):
                counts,tokens=Counter(),Counter()
                for row in rows(root,manifest,split):
                    check_row(row)
                    require(row.get("profile", LEGACY_PROFILE) == profile, "row/runtime profile mismatch")
                    try:db.execute("INSERT INTO ids VALUES (?)",(row["id"],))
                    except sqlite3.IntegrityError:raise ValueError("duplicate row id") from None
                    db.execute("INSERT OR IGNORE INTO families VALUES (?,?)",(row["family"],split))
                    require(db.execute("SELECT split FROM families WHERE family=?",(row["family"],)).fetchone()[0]==split,"family leakage")
                    key=appraisal.experience.digest([row["messages"],row["target"]])
                    try:db.execute("INSERT INTO examples VALUES (?)",(key,))
                    except sqlite3.IntegrityError:raise ValueError("duplicate or cross-split example") from None
                    data=encode(adapter,row,limit)
                    role=row["role"]
                    counts[role]+=1
                    tokens[role]+=sum(t!=-100 for t in data["labels"])
                    if role!="cognition":
                        body=json.loads(row["messages"][1]["content"])
                        mapping=body.pop("choices")
                        identity=(split,role,row["pair_id"])
                        values=(row["family"],appraisal.experience.digest(body),row["gold_label"],row["target"],
                                json.dumps(sorted(mapping.items()),ensure_ascii=False,separators=(",",":")))
                        old=db.execute("SELECT family,digest,label,target,mapping,complete FROM pairs WHERE split=? AND role=? AND pair_id=?",identity).fetchone()
                        if old is None:
                            db.execute("INSERT INTO pairs VALUES (?,?,?,?,?,?,?,?,0)",identity+values)
                        else:
                            require(old[-1]==0 and old[:3]==values[:3] and old[3]!=values[3] and old[4]!=values[4],"invalid counterbalanced pair")
                            db.execute("UPDATE pairs SET complete=1 WHERE split=? AND role=? AND pair_id=?",identity)
                require(all(counts[r]>0 for r in roles),"missing role in split")
                report[split]={"rows":dict(counts),"target_tokens":dict(tokens)}
                db.commit()
            require(db.execute("SELECT 1 FROM pairs WHERE complete=0 LIMIT 1").fetchone() is None,"invalid counterbalanced pair")
            return report
        finally:
            db.close()


def profile_identity(manifest):
    """Derive run and adapter identity from the same validated profile."""
    profile = manifest.get("profile", LEGACY_PROFILE)
    require(profile in (LEGACY_PROFILE, COGNITION_PROFILE), "unknown runtime profile")
    schema = SUCCESSOR_SCHEMA if profile == COGNITION_PROFILE else SCHEMA
    runtime = fingerprint(profile)
    require(manifest["schema"] == schema and manifest["runtime_files"] == runtime,
            "export/runtime version mismatch")
    identity = dict(schema=schema, runtime=runtime)
    if profile == COGNITION_PROFILE:
        require(manifest.get("encoding") == successor.ENCODING, "cognition encoding version mismatch")
        identity["runtime_profile"] = dict(profile=profile, encoding=successor.ENCODING)
    return identity


def run(args):
    # Do not allow a VM-local root or an environment override in the Colab entry point.
    root = Path(args.data).resolve()
    output = Path(args.output).resolve()
    require(os.path.ismount("/content/drive") and output.is_relative_to(Path("/content/drive/MyDrive")) and output != Path("/content/drive/MyDrive"), "mounted Drive run subdirectory required")
    require("ARAM_DURABLE_OUTPUT_ROOT" not in os.environ, "durable root override not permitted")
    require(args.steps >= 10 and args.steps % durable.SAVE_STEPS == 0, "steps must be >=10 and divisible by save interval")
    import torch
    from transformers import AutoConfig, AutoTokenizer, GenerationConfig, AutoModelForCausalLM, TrainingArguments, Trainer, TrainerCallback, DataCollatorForSeq2Seq, set_seed
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from datasets import Dataset
    from huggingface_hub import snapshot_download
    require(not args.execute or torch.cuda.is_available(), "GPU required for training")
    set_seed(args.seed)
    manifest = durable.read_json(root / "manifest.json")
    require(not args.execute or manifest.get("profile") != COGNITION_PROFILE,
            "successor training requires a separately authorized production release")
    local = snapshot_download(BASE, revision=REVISION, token=os.environ.get("HF_TOKEN"),
                              allow_patterns=None if args.execute else ["*.json","*.jinja","*.model","*.txt","*.tiktoken"])
    tokenizer = AutoTokenizer.from_pretrained(local, trust_remote_code=False, local_files_only=True)
    config = AutoConfig.from_pretrained(local, trust_remote_code=False, local_files_only=True)
    require(config.model_type == "qwen3", "unexpected model type")
    generation_config = GenerationConfig.from_pretrained(local, local_files_only=True)
    adapter = LocalTransformersAdapter(SimpleNamespace(config=config,generation_config=generation_config),
                                       tokenizer,max_input_tokens=4096,max_new_tokens=512)
    if manifest.get("profile") == COGNITION_PROFILE:
        adapter.production_tokenizer_path = Path(local)
    report = inspect_export(root, manifest, adapter, args.max_length)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    if not args.execute:
        return
    require(args.verification_receipt is not None, "reviewed fault-test receipt required before any GPU training")
    receipt = durable.read_json(Path(args.verification_receipt))
    require(receipt.get("trainer_sha256") == durable.digest(Path(__file__)) and receipt.get("persistence_sha256") == durable.digest(Path(durable.__file__)) and receipt.get("status") == "PASS" and all(receipt.get("cases",{}).get(k) == "PASS" for k in ("sigkill","interrupted_save","corruption","fresh_process_resume","final_checkpoint_resume")), "missing or stale fault-test evidence")
    require(args.recovery_probe or args.resume, "first training invocation must be recovery probe")
    require(args.recovery_probe or not args.resume or (output/"probe-sealed.json").is_file(), "recovery probe evidence missing")
    require(manifest.get("experiment1_training_authorized") is True, "explicit reviewed experiment training authorization required")
    options = dict(torch_dtype=torch.float16, local_files_only=True, trust_remote_code=False)
    if args.precision == "qlora":
        from transformers import BitsAndBytesConfig
        options.update(quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",
                       bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16),device_map={"":0})
    model = AutoModelForCausalLM.from_pretrained(local, **options)
    if args.precision == "qlora":
        model = prepare_model_for_kbit_training(model,use_gradient_checkpointing=True,
                                                  gradient_checkpointing_kwargs={"use_reentrant":False})
    else:
        model.to("cuda")
    model.config.use_cache = False
    model = get_peft_model(model,LoraConfig(r=args.rank,lora_alpha=2*args.rank,lora_dropout=.05,bias="none",
                         target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],task_type="CAUSAL_LM"))
    for p in model.parameters():
        if p.requires_grad:
            require(p.dtype == torch.float32,"trainable adapter must be FP32")
    model.print_trainable_parameters()
    identity = {**profile_identity(manifest), "model":BASE,"revision":REVISION,
                "manifest":durable.digest(root/"manifest.json"), "trainer":durable.digest(Path(__file__)),
                "persistence":durable.digest(Path(durable.__file__)),
                "versions":{k:version(k) for k in ("torch","transformers","peft","accelerate","datasets")},
                "bitsandbytes":version("bitsandbytes") if args.precision=="qlora" else None,
                "gpu":torch.cuda.get_device_name(0),"rank":args.rank,"lr":args.lr,"seed":args.seed,
                "max_length":args.max_length,"steps":args.steps,"precision":args.precision,
                "batch":1,"accum":args.accum,"save_steps":durable.SAVE_STEPS}
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    def encoded(split):
        # Arrow-backed disk cache; no giant Python list of tokenized sequences.
        def generator():
            for row in rows(root,manifest,split):
                yield encode(adapter,row,args.max_length)
        return Dataset.from_generator(generator, cache_dir="/content/aram-exp1-arrow",keep_in_memory=False)
    train = encoded("train")
    val = encoded("validation")
    fit(args,output,model,tokenizer,train,val,identity,report)


def fit(args, output, model, tokenizer, train, val, identity, report, *, cpu_test=False, cpu_reference=False):
    """Shared production fit path; CPU-only test harness supplies a tiny local model and synthetic rows.

    The public CLI never sets the private test flags or bypasses authorization.
    """
    from transformers import TrainingArguments, Trainer, TrainerCallback, DataCollatorForSeq2Seq
    require(not cpu_reference or cpu_test,"reference mode is CPU harness only")
    durable.open_run(output,identity,args.resume)
    durable.atomic_json(output/"export-report.json",report)
    trainer_dir = output/"trainer"
    training_args = TrainingArguments(output_dir=str(trainer_dir),max_steps=args.steps,
                per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=args.accum,
                learning_rate=args.lr,seed=args.seed,data_seed=args.seed,fp16=not cpu_test,bf16=False,use_cpu=cpu_test,
                gradient_checkpointing=True,gradient_checkpointing_kwargs={"use_reentrant":False},
                optim="adamw_torch",save_strategy="steps",save_steps=durable.SAVE_STEPS,save_total_limit=None,
                save_only_model=False,logging_steps=1,logging_nan_inf_filter=False,report_to=[],
                dataloader_num_workers=0,remove_unused_columns=False,prediction_loss_only=True)
    durable.require_checkpointing(training_args)
    trainer = Trainer(model=model,args=training_args,train_dataset=train,eval_dataset=val,
                      processing_class=tokenizer,data_collator=DataCollatorForSeq2Seq(tokenizer,label_pad_token_id=-100))
    needs_scaler = trainer.accelerator.scaler is not None
    valid = durable.checkpoints(trainer_dir,needs_scaler,discard_invalid=args.resume)
    quarantine = trainer_dir/durable.QUARANTINE
    if args.resume and not valid and (quarantine.exists() or (output/"started.json").exists()):
        raise RuntimeError("progress exists but no verified checkpoint; preserve evidence and stop")
    if not args.resume:
        require(not valid and not (output/"started.json").exists(), "existing progress")
    resume_path = valid[-1] if valid else None
    if args.resume and not cpu_reference:
        probe = durable.read_json(output/"probe-sealed.json")
        require(resume_path is not None and int(resume_path.name.split("-")[-1]) >= probe["step"], "resume below recovery probe")
        # A SIGKILL between a later checkpoint seal and the recovery marker must not strand a valid checkpoint.
        if int(resume_path.name.split("-")[-1]) > probe["step"] and not (output/"recovery-observed.json").exists():
            durable.atomic_json(output/"recovery-observed.json",{"from":f"checkpoint-{probe['step']}","to":int(resume_path.name.split("-")[-1]),"recovered_seal":True})
    if args.resume:
        # Rotation can itself be interrupted or skipped by a kill immediately after a seal.
        # Do not touch corrupt evidence; checkpoints() already quarantined it.
        for old in valid[:-durable.KEEP_CHECKPOINTS]:
            shutil.rmtree(old)
    if (output/"training-complete.json").exists():
        require(durable.sealed_files_valid(output/"adapter"), "completed adapter corrupted")
        require(adapter_profile_matches(output/"adapter", identity), "completed adapter profile mismatch")
        require(resume_path is not None and resume_path.name == f"checkpoint-{args.steps}", "completed run missing final checkpoint")
        require(durable.read_json(output/"adapter"/"checkpoint-source.json") ==
                {"sha256":durable.digest(resume_path/durable.SEAL)}, "completed adapter/checkpoint mismatch")
        print("Already complete; no extra optimizer step.")
        return
    class Save(TrainerCallback):
        def on_log(self, args, state, control, logs=None, **kwargs):
            require(all(math.isfinite(float(logs[k])) for k in ("loss","grad_norm","eval_loss") if logs and k in logs), "nonfinite training metric")
        def on_save(self, args, state, control, **kwargs):
            path = trainer_dir/f"checkpoint-{state.global_step}"
            durable.seal_files(path)
            require(durable.checkpoint_valid(path,needs_scaler), "checkpoint incomplete")
            if self_probe and not (output/"probe-sealed.json").exists():
                durable.atomic_json(output/"probe-sealed.json",{"step":state.global_step})
                print("SEALED_RECOVERY_PROBE: intentional SIGKILL after verified checkpoint",flush=True)
                os.kill(os.getpid(),signal.SIGKILL)
            if resume_path is not None and state.global_step > int(resume_path.name.split("-")[-1]):
                durable.atomic_json(output/"recovery-observed.json",{"from":resume_path.name,"to":state.global_step})
            for old in durable.checkpoints(trainer_dir,needs_scaler)[:-durable.KEEP_CHECKPOINTS]:
                shutil.rmtree(old)
            return control
    self_probe = args.recovery_probe
    trainer.add_callback(Save())
    durable.cached_stage(output/"baseline.json",lambda:trainer.evaluate())
    durable.atomic_json(output/"started.json",{"checkpoint":str(resume_path) if resume_path else None})
    if resume_path is not None and int(resume_path.name.split("-")[-1]) >= args.steps:
        from peft.utils.save_and_load import load_peft_weights,set_peft_model_state_dict
        set_peft_model_state_dict(model,load_peft_weights(str(resume_path),device=str(model.device)))
        history = durable.read_json(resume_path/"trainer_state.json")["log_history"]
    else:
        trainer.train(resume_from_checkpoint=str(resume_path) if resume_path else None)
        history = trainer.state.log_history
    require(cpu_reference or (output/"recovery-observed.json").exists(),"fresh-process checkpoint continuation not recorded")
    require(durable.checkpoints(trainer_dir,needs_scaler)[-1].name == f"checkpoint-{args.steps}","final full-state checkpoint missing")
    final = output/"adapter"
    source = durable.digest(trainer_dir/f"checkpoint-{args.steps}"/durable.SEAL)
    if final.exists() and (not durable.sealed_files_valid(final) or
            not (final/"checkpoint-source.json").exists() or
            durable.read_json(final/"checkpoint-source.json") != {"sha256":source} or
            not adapter_profile_matches(final, identity)):
        quarantine.mkdir(exist_ok=True)
        import uuid
        os.replace(final,quarantine/("adapter-"+uuid.uuid4().hex))
    if not final.exists():
        final.mkdir()
        seal_adapter(final, model, tokenizer, source, identity.get("runtime_profile"))
    require(durable.sealed_files_valid(final),"adapter seal invalid")
    after_path = output/"after.json"
    if after_path.exists() and durable.read_json(after_path).get("checkpoint_sha256") != source:
        quarantine.mkdir(exist_ok=True)
        import uuid
        os.replace(after_path,quarantine/("after-"+uuid.uuid4().hex+".json"))
    durable.cached_stage(after_path,lambda:{"checkpoint_sha256":source,"metrics":trainer.evaluate()})
    durable.atomic_json(output/"train-history.json",history)
    durable.atomic_json(output/"training-complete.json",{"steps":args.steps,"semantic_acceptance":"NOT RUN","sealed_test":"NOT RUN","runtime_calibration":"NOT RUN"})
    print("Adapter saved. Merge/export and independent runtime evaluation remain separate gates.")


def adapter_profile_matches(path, identity):
    marker = path / "runtime-profile.json"
    expected = identity.get("runtime_profile")
    return (not marker.exists() if expected is None
            else marker.is_file() and durable.read_json(marker) == expected)


def seal_adapter(path, model, tokenizer, checkpoint_sha, runtime_profile=None):
    model.save_pretrained(path)
    tokenizer.save_pretrained(path)
    durable.atomic_json(path / "checkpoint-source.json", {"sha256": checkpoint_sha})
    if runtime_profile is not None:
        durable.atomic_json(path / "runtime-profile.json", runtime_profile)
    durable.seal_files(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--max-length",type=int,default=4608)
    p.add_argument("--steps",type=int,default=20)
    p.add_argument("--rank",type=int,choices=[16,32,64],default=16)
    p.add_argument("--lr",type=float,default=5e-5)
    p.add_argument("--accum",type=int,default=8)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--precision",choices=["fp16","qlora"],default="fp16")
    p.add_argument("--verification-receipt")
    p.add_argument("--execute",action="store_true")
    p.add_argument("--recovery-probe",action="store_true")
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    require(not (args.recovery_probe and args.resume),"probe and resume are separate invocations")
    require(not args.recovery_probe or args.steps > durable.SAVE_STEPS,"probe requires a later checkpoint")
    require(1<=args.accum and 0<args.lr<=2e-4 and 1<=args.max_length<=4608,"invalid experiment limits")
    run(args)

if __name__=="__main__":
    main()
