"""Separate four-theme initial diagnostic, not T8 or a production release.

Default: pinned tokenizer and fresh reference replay only. GPU preflight
loads the frozen base/LoRA and tests a forward pass without optimization.
Owner-approved limited diagnostic: explicit local operator opt-in, frozen
run identity and real recovery evidence. No production release or signed
independent-review claim.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace

from aram_chain import COGNITION_PROFILE, Generation, Policy, successor, require
from aram_runtime import protocol_sft as durable
from training import aram_v2_approval as approval
from training import aram_v2_exp1 as trainer
from training import aram_v2_production as production
from training import aram_v2_four_theme_prepare as prep

ROOT = Path(__file__).resolve().parents[1]
VAL_SOURCE = ROOT / "data/candidates/four-theme-eval/open-validation-r1.json"
VAL_IDS = ("V04","V05","V08","V09","V22")
SCHEMA = "four-theme-initial-diagnostic-direct-v2"
FILES = ("train-candidate.jsonl","validation-reference.jsonl","run-plan.json")
FAULT_RECEIPT = ROOT / "docs/training/evidence/four-theme-shared-fit-fault-tests.json"
FAULT_SHA256 = "58bdb54036034c75b66a83439b7bcb3c2661e9d43e4dc2770fdcfc642fe82147"
APPROVAL_NAME = "operator-approval.json"


def hash_json(value):
    return hashlib.sha256(approval.canonical(value)).hexdigest()


def pins():
    paths = [Path(__file__),Path(prep.__file__),Path(trainer.__file__),
             Path(durable.__file__),Path(approval.__file__),Path(production.__file__),
             ROOT/"tests/aram_v2_four_theme_replay.py",
             ROOT/"tests/aram_v2_four_theme_open_eval.py",production.CONTRACT_PATH,
             FAULT_RECEIPT, ROOT/"training/aram_v2_four_theme_evaluate.py"]
    return {p.relative_to(ROOT).as_posix():durable.digest(p) for p in paths}


def validation_rows(report,adapter):
    require(report["status"]=="PASS" and report["source_sha256"]==durable.digest(VAL_SOURCE)
            and report["runtime"]==trainer.fingerprint(COGNITION_PROFILE)
            and report["tokenizer_revision"]==trainer.REVISION
            and report["training_authorized"] is False and report["live_inference"]=="NOT RUN",
            "validation replay identity")
    commands=list(successor.note_commands(Policy().commands+("note",)))
    calls=report["calls"]
    require(len(calls)==16 and tuple(dict.fromkeys(c["history"] for c in calls))==VAL_IDS,
            "validation allocation")
    rows=[]
    for c in calls:
        require(c["status"]=="PASS" and c["checks"] and all(v is True for v in c["checks"].values()),
                "failed validation replay")
        messages,target=c["messages"],c["reference"]
        rows.append(dict(id=f"open-validation/{c['history']}/{c['turn']}",
                         family="open-validation/"+c["history"],role="cognition",
                         profile=COGNITION_PROFILE,encoding=successor.ENCODING,
                         commands=commands,messages=messages,target=target,review="fixture_only",
                         replay_sha256=hashlib.sha256(json.dumps([messages,target],ensure_ascii=False).encode()).hexdigest()))
    return rows


def checked_rows(train,val,adapter):
    require(len(train)==71 and len(val)==16,"wrong row count")
    require({r["family"] for r in train}=={"review/"+h for h in prep.HISTORIES}
            and {r["family"] for r in val}=={"open-validation/"+h for h in VAL_IDS},"wrong families")
    seen_ids,seen_prompts,seen_targets=set(),set(),set()
    encoded={}
    counts={}
    for split,rows in (("train",train),("validation",val)):
        out=[]
        for r in rows:
            p=hash_json(r["messages"])
            t=hash_json(r["target"])
            require(r["id"] not in seen_ids and p not in seen_prompts and t not in seen_targets,
                    "duplicate or cross-split prompt/target")
            seen_ids.add(r["id"]); seen_prompts.add(p); seen_targets.add(t)
            e=trainer.encode(adapter,r,prep.SETTINGS["max_length"],fixture=True)
            n=len(adapter.encode(r["messages"]))
            require(e["labels"]==[-100]*n+e["input_ids"][n:]
                    and adapter.decode_generated(e["input_ids"][n:])==Generation(r["target"],True),
                    "invalid native completion mask")
            out.append(e)
        encoded[split]=out
        counts[split]=dict(rows=len(out),input_tokens=sum(x["labels"].count(-100) for x in out),
                           target_tokens=sum(sum(y!=-100 for y in x["labels"]) for x in out),
                           max_sequence=max(len(x["input_ids"]) for x in out))
    require(counts["train"]["input_tokens"]==44747 and counts["train"]["target_tokens"]==6291,
            "frozen training exposure changed")
    return encoded,counts


def bundle(train_replay,val_replay,snapshot,root):
    root=Path(root).resolve()
    adapter=production.load_production_adapter(snapshot)
    train_bytes,_=prep.build_rows(json.loads(Path(train_replay).read_bytes()),adapter)
    train=[json.loads(x) for x in train_bytes.splitlines()]
    val=validation_rows(json.loads(Path(val_replay).read_bytes()),adapter)
    val_bytes=b"".join(prep.compact(x)+b"\n" for x in val)
    _,counts=checked_rows(train,val,adapter)
    plan=dict(schema=SCHEMA,settings=prep.SETTINGS,runtime=trainer.fingerprint(COGNITION_PROFILE),
              tokenizer_sha256=production.tokenizer_identity(),code=pins(),
              train_source_sha256=prep.SOURCE_HASH,validation_source_sha256=durable.digest(VAL_SOURCE),
              train_sha256=prep.ROWS_HASH,validation_sha256=hashlib.sha256(val_bytes).hexdigest(),
              counts=counts,validation_type="open_reference_not_independently_authored",
              sealed_status="NOT CREATED; required before final evaluation, not claimed here",
              production_release=False,training_authorized=False,
              approval_mode="explicit_local_operator",independent_review="NOT PERFORMED")
    root.mkdir(parents=True,exist_ok=True)
    for name,data in zip(FILES,(train_bytes,val_bytes,approval.canonical(plan)+b"\n"),strict=True):
        prep.write_once(root/name,data)
    print("FOUR_THEME_RUN_PREFLIGHT_PASS",json.dumps(counts),flush=True)
    return plan


def fresh_bundle(snapshot,root):
    sys.path.insert(0,str(ROOT/"tests"))
    from aram_v2_four_theme_replay import run as train_replay
    from aram_v2_four_theme_open_eval import run as val_replay
    with tempfile.TemporaryDirectory(prefix="aram-four-theme-run-") as tmp:
        tmp=Path(tmp)
        train_replay(tmp,snapshot)
        val_replay(tmp,snapshot)
        return bundle(tmp/"four-theme-review-replay.json",
                      tmp/"four-theme-open-validation-reference-replay.json",snapshot,root)


def load_bundle(root,adapter):
    plan=approval.read_json(root/"run-plan.json")
    require(plan["schema"]==SCHEMA and plan["training_authorized"] is False
            and plan["production_release"] is False and plan["settings"]==prep.SETTINGS
            and plan["approval_mode"]=="explicit_local_operator"
            and plan["independent_review"]=="NOT PERFORMED"
            and plan["code"]==pins() and plan["runtime"]==trainer.fingerprint(COGNITION_PROFILE)
            and plan["tokenizer_sha256"]==production.tokenizer_identity()
            and plan["train_source_sha256"]==prep.SOURCE_HASH
            and plan["validation_source_sha256"]==durable.digest(VAL_SOURCE)
            and plan["train_sha256"]==prep.ROWS_HASH,"stale run plan")
    raw=[(root/p).read_bytes() for p in FILES[:2]]
    require([hashlib.sha256(b).hexdigest() for b in raw]==[plan["train_sha256"],plan["validation_sha256"]],
            "changed dataset")
    train,val=[[json.loads(l) for l in b.splitlines()] for b in raw]
    encoded,counts=checked_rows(train,val,adapter)
    require(counts==plan["counts"],"changed token exposure")
    return plan,train+val,encoded


def fault_check():
    require(durable.digest(FAULT_RECEIPT)==FAULT_SHA256,"CPU recovery receipt changed")
    r=approval.read_json(FAULT_RECEIPT)
    require(r["trainer_sha256"]==durable.digest(Path(trainer.__file__))
            and r["persistence_sha256"]==durable.digest(Path(durable.__file__))
            and r["status"]=="PASS"
            and all(r["cases"].get(k)=="PASS" for k in
                    ("sigkill","interrupted_save","corruption","fresh_process_resume",
                     "final_checkpoint_resume","all_corrupt","completed_reopen")),
            "shared fit or CPU recovery evidence changed; reverify before training")


def check_gpu_report(root,identity=None):
    r=approval.read_json(root/"gpu-preflight.json")
    require(r["status"]=="PASS" and r["scope"]=="load_and_forward_only_no_optimizer"
            and r["plan_sha256"]==durable.digest(root/"run-plan.json")
            and r["revision"]==trainer.REVISION
            and (identity is None or r["identity"]==identity),
            "GPU preflight missing, stale or environment changed")
    return r


def direct_binding(root,output):
    fault_check()
    check_gpu_report(root)
    return dict(schema=SCHEMA,
                files={name:durable.digest(root/name) for name in FILES},
                fault_sha256=FAULT_SHA256,
                gpu_preflight_sha256=durable.digest(root/"gpu-preflight.json"),
                output=str(Path(output).resolve()),settings=prep.SETTINGS,
                scope="initial_open_validation_diagnostic_only",
                approval_mode="explicit_local_operator",
                independent_review="NOT PERFORMED",production_release=False,
                sealed_evaluation=False)


def authorize(root,output,*,approve=False,initial=False):
    """Local explicit opt-in, not a cryptographic proof of operator identity.

    Create once before the initial probe, then require exact identity on all
    resumes and evaluations. Never writes a production release/approval.
    """
    binding=direct_binding(root,output)
    path=root/APPROVAL_NAME
    record=dict(binding=binding,operator_opt_in=True)
    if initial:
        require(approve,"explicit --approve-initial-diagnostic required")
        require(not output.exists(),"existing run; refuse new probe")
        prep.write_once(path,approval.canonical(record)+b"\n")
    else:
        require(path.is_file(),"initial operator approval missing")
        require(approval.read_json(path)==record,"operator approval or run identity changed")
    return binding


def mounted_path(path):
    p=Path(path).resolve()
    drive=Path("/content/drive/MyDrive")
    require(os.path.ismount("/content/drive") and p!=drive and p.is_relative_to(drive)
            and "ARAM_DURABLE_OUTPUT_ROOT" not in os.environ,"mounted Drive subdirectory required")
    return p


def gpu_identity():
    import torch
    require(torch.cuda.is_available(),"GPU required")
    return dict(gpu=torch.cuda.get_device_name(0),
                versions={k:version(k) for k in ("torch","transformers","peft","accelerate","datasets")})


def load_model(local,tokenizer):
    import torch
    from transformers import AutoModelForCausalLM,set_seed
    from peft import LoraConfig,get_peft_model
    s=prep.SETTINGS
    set_seed(s["seed"])
    model=AutoModelForCausalLM.from_pretrained(local,torch_dtype=torch.float16,
                  local_files_only=True,trust_remote_code=False).to("cuda")
    require(model.config.model_type=="qwen3","wrong model architecture")
    model.config.use_cache=False
    model=get_peft_model(model,LoraConfig(r=s["rank"],lora_alpha=s["lora_alpha"],
                lora_dropout=s["lora_dropout"],bias="none",target_modules=s["target_modules"],task_type="CAUSAL_LM"))
    require(all(p.dtype==torch.float32 for p in model.parameters() if p.requires_grad),
            "trainable adapter must be FP32")
    require(any(p.requires_grad for p in model.parameters()),"no trainable parameters")
    if tokenizer.pad_token_id is None: tokenizer.pad_token=tokenizer.eos_token
    tokenizer.padding_side="right"
    return model


def snapshot(weights=False):
    from huggingface_hub import snapshot_download
    p=Path(snapshot_download(trainer.BASE,revision=trainer.REVISION,token=os.environ.get("HF_TOKEN"),
                             allow_patterns=None if weights else list(production.TOKENIZER_FILES)))
    require(p.name==trainer.REVISION,"snapshot revision mismatch")
    return p


def gpu_preflight(root,encoded,adapter):
    import torch
    mounted_path(root)
    identity=gpu_identity()
    model=load_model(snapshot(True),adapter.tokenizer)
    model.eval()
    longest=max(encoded["train"]+encoded["validation"],key=lambda e:len(e["input_ids"]))
    batch={k:torch.tensor([v],device="cuda") for k,v in longest.items()}
    torch.cuda.reset_peak_memory_stats()
    with torch.no_grad():
        loss=model(**batch).loss
    require(torch.isfinite(loss).item(),"nonfinite forward")
    free,total=torch.cuda.mem_get_info()
    report=dict(status="PASS",scope="load_and_forward_only_no_optimizer",
                plan_sha256=durable.digest(root/"run-plan.json"),identity=identity,
                revision=trainer.REVISION,sequence=len(longest["input_ids"]),
                forward_loss=float(loss),peak_bytes=torch.cuda.max_memory_allocated(),
                free_bytes=free,total_bytes=total)
    # Never silently overwrite a prior measured environment.
    prep.write_once(root/"gpu-preflight.json",approval.canonical(report)+b"\n")
    print(json.dumps(report),flush=True)


def execute(root,output,adapter,plan,encoded,binding,args):
    import fcntl
    from datasets import Dataset
    identity=gpu_identity()
    check_gpu_report(root,identity)
    # Hold a sibling lock throughout the shared fit path, including intentional SIGKILL.
    output.parent.mkdir(parents=True,exist_ok=True)
    with (output.parent/(output.name+".lock")).open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(args.recovery_probe != args.resume,"select initial probe or resume")
        if args.resume: require((output/"probe-sealed.json").is_file(),"recovery probe missing")
        model=load_model(snapshot(True),adapter.tokenizer)
        s=prep.SETTINGS
        fitargs=SimpleNamespace(**{k:s[k] for k in ("steps","accum","lr","seed")},
                                resume=args.resume,recovery_probe=args.recovery_probe)
        run_identity=dict(schema=SCHEMA,runtime=plan["runtime"],
                          runtime_profile=dict(profile=COGNITION_PROFILE,encoding=successor.ENCODING),
                          model=trainer.BASE,revision=trainer.REVISION,settings=s,
                          authorization=hash_json(binding),**identity)
        trainer.fit(fitargs,output,model,adapter.tokenizer,
                    Dataset.from_list(encoded["train"]),Dataset.from_list(encoded["validation"]),
                    run_identity,plan["counts"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",required=True)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--gpu-preflight",action="store_true")
    modes.add_argument("--execute",action="store_true")
    p.add_argument("--output")
    p.add_argument("--approve-initial-diagnostic",action="store_true",
                   help="explicit opt-in to the limited 10-step diagnostic; not a production approval")
    p.add_argument("--recovery-probe",action="store_true")
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    root=Path(args.data).resolve()
    require(args.execute or not (args.recovery_probe or args.resume or args.approve_initial_diagnostic),
            "execution flags without execution")
    if args.gpu_preflight or args.execute: mounted_path(root)
    if args.execute:
        require(args.approve_initial_diagnostic and args.output,
                "explicit --approve-initial-diagnostic and --output required")
        require(args.recovery_probe != args.resume,"select initial probe or resume")
        output=mounted_path(args.output)
        require(not output.is_relative_to(root) and not root.is_relative_to(output),"separate run and data directories")
    local=snapshot()
    # Always reconstruct from frozen sources; existing artifacts must match exactly.
    fresh_bundle(local,root)
    adapter=production.load_production_adapter(local)
    plan,rows,encoded=load_bundle(root,adapter)
    if args.gpu_preflight:
        gpu_preflight(root,encoded,adapter)
    elif args.execute:
        check_gpu_report(root,gpu_identity())
        binding=authorize(root,output,approve=args.approve_initial_diagnostic,
                          initial=args.recovery_probe)
        execute(root,output,adapter,plan,encoded,binding,args)
    else:
        fault_check()
        print("Prepared only. No weights loaded. Explicit operator opt-in required to train.")


if __name__=="__main__":
    main()
