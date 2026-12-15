"""R7 bounded pilot: actual replay, native SFT, durable fit, open comparison.
Separate from production release. No optimization without explicit local opt-in.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
RUNTIME_PIN = "ef018c442af36cd4380a1a2522e5367c33e77212"
SCHEMA = "r7-open-pilot-v1"
SOURCE = HERE / "A-Y_R7_candidate.json"
TRACE = HERE / "A-Y_R7_expected_trace.json"
VERIFIER = HERE / "verify_first25.py"
SOURCE_SHA = "cb1e77722e7ded65021db5224aaef96094a11451793d9aa66f4e22f5f0c3796c"
TRACE_SHA = "a3d7201f4423e735441f5137155e7c31320e7da996536da0ff6a6a159b0a5f04"
FILES = ("train.jsonl", "validation.jsonl", "run-plan.json")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def rows_bytes(rows):
    return b"".join(canonical(r) + b"\n" for r in rows)


def setup(repo):
    global trainer, runner, prep, production, durable, evaluator, require, Generation, Policy, successor, COGNITION_PROFILE, SETTINGS
    assert subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip() == RUNTIME_PIN, "runtime pin mismatch"
    assert not subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"], text=True).strip(), "tracked runtime changed"
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "tests"))
    from aram_chain import require, Generation, Policy, successor, COGNITION_PROFILE
    from aram_runtime import protocol_sft as durable
    from training import aram_v2_exp1 as trainer, aram_v2_four_theme_run as runner
    from training import aram_v2_four_theme_prepare as prep, aram_v2_production as production
    from training import aram_v2_four_theme_evaluate as evaluator
    SETTINGS = dict(prep.SETTINGS, steps=20)
    require(durable.digest(SOURCE) == SOURCE_SHA and durable.digest(TRACE) == TRACE_SHA, "R7 source changed")
    runner.fault_check()


def identity():
    return dict(schema=SCHEMA, settings=SETTINGS, runtime_pin=RUNTIME_PIN,
                runtime=trainer.fingerprint(COGNITION_PROFILE), tokenizer_sha256=production.tokenizer_identity(),
                source_sha256=SOURCE_SHA, trace_sha256=TRACE_SHA,
                runner_sha256=durable.digest(Path(__file__)), verifier_sha256=durable.digest(VERIFIER),
                validation_sha256=durable.digest(runner.VAL_SOURCE),
                shared_fit_sha256=durable.digest(Path(trainer.__file__)),
                persistence_sha256=durable.digest(Path(durable.__file__)),
                recovery_receipt_sha256=runner.FAULT_SHA256,
                validation_scope="previous open references; not independent or sealed",
                production_release=False, training_authorized=False)


def encode_splits(train, val, adapter):
    require(len(train)==159 and len(val)==16, "unexpected row count")
    require(len({r["family"] for r in train})==25 and len({r["family"] for r in val})==5, "family count mismatch")
    require(not ({r["family"] for r in train} & {r["family"] for r in val}), "family overlap")
    seen_ids, seen_prompts, seen_targets = set(), set(), set()
    encoded, counts = {}, {}
    for split, rows in (("train", train), ("validation", val)):
        out = []
        for row in rows:
            p, t = sha(canonical(row["messages"])), sha(canonical(row["target"]))
            require(row["id"] not in seen_ids and p not in seen_prompts and t not in seen_targets, "duplicate or cross-split prompt/target")
            seen_ids.add(row["id"]); seen_prompts.add(p); seen_targets.add(t)
            enc = trainer.encode(adapter, row, SETTINGS["max_length"], fixture=True)
            prefix = list(adapter.encode(row["messages"]))
            n = len(prefix)
            suffix = enc["input_ids"][n:]
            require(enc["input_ids"][:n]==prefix and enc["labels"]==[-100]*n+suffix
                    and suffix[-1]==adapter.tokenizer.eos_token_id
                    and adapter.decode_generated(suffix)==Generation(row["target"], True), "native mask, EOS or roundtrip mismatch")
            out.append(enc)
        encoded[split] = out
        counts[split] = dict(rows=len(out), input_tokens=sum(e["labels"].count(-100) for e in out),
                             target_tokens=sum(sum(x!=-100 for x in e["labels"]) for e in out),
                             max_sequence=max(len(e["input_ids"]) for e in out))
    require(counts["train"]["input_tokens"]==124136 and counts["train"]["target_tokens"]==20658, "R7 token count differs from actual CI")
    return encoded, counts


def prepare(data, repo, snap, adapter):
    from aram_v2_four_theme_open_eval import run as val_replay
    if (data / "run-plan.json").exists():
        return load(data, adapter)
    with tempfile.TemporaryDirectory(prefix="aram-r7-") as td:
        tmp=Path(td)
        report=tmp/"r7-replay.json"
        subprocess.run([sys.executable,str(VERIFIER),"--repo",str(repo),"--tokenizer",str(snap),"--output",str(report)],check=True)
        r=durable.read_json(report)
        require(r["status"]=="PASS" and r["source_sha256"]==SOURCE_SHA
                and r["projected_trace_sha256"]==TRACE_SHA and r["runtime_fingerprint"]==trainer.fingerprint(COGNITION_PROFILE)
                and r["tokenizer_revision"]==trainer.REVISION and not r["errors"], "R7 replay failed")
        calls=r["passes"]["sqlite_and_native_tokenizer"]["calls"]
        require(len(calls)==173 and all(c["status"]=="PASS" and c["committed"] and all(c["checks"].values()) for c in calls), "incomplete replay")
        histories={h["id"]:h for h in json.loads(SOURCE.read_bytes())["histories"]}
        train=[]
        for c in calls:
            if c["purpose"]!="supervised": continue
            hid, idx = c["history"], c["turn"]
            h=histories[hid]; source_turn=h["turns"][idx-1]
            require(source_turn["purpose"]=="supervised" and source_turn["output"]==c["target"], "target substitution")
            commands=successor.note_commands(Policy().commands+("note",))+(("ask",) if h.get("answers") is not None else ())
            train.append(dict(id=f"r7/{hid}/{idx}",family="r7/"+hid,role="cognition",profile=COGNITION_PROFILE,
                              encoding=successor.ENCODING,commands=list(commands),messages=c["messages"],target=c["target"],
                              review="fixture_only",replay_sha256=sha(canonical([hid,idx,c["messages"],c["target"]]))))
        val_replay(tmp,snap)
        val=runner.validation_rows(durable.read_json(tmp/"four-theme-open-validation-reference-replay.json"),adapter)
        encoded,counts=encode_splits(train,val,adapter)
        raw=[rows_bytes(train),rows_bytes(val)]
        plan=dict(identity(),row_hashes=[sha(b) for b in raw],counts=counts)
        data.mkdir(parents=True,exist_ok=True)
        # Original reports include runtime receipts; retain once, never silently replace.
        for name, src in (("r7-replay.json",report),("open-reference-replay.json",tmp/"four-theme-open-validation-reference-replay.json")):
            if not (data/name).exists(): prep.write_once(data/name,src.read_bytes())
        for name,b in zip(FILES,raw+[canonical(plan)+b"\n"],strict=True): prep.write_once(data/name,b)
    return load(data,adapter)


def load(data, adapter):
    plan=durable.read_json(data/"run-plan.json")
    require(all(plan.get(k)==v for k,v in identity().items()),"plan identity changed")
    raw=[(data/n).read_bytes() for n in FILES[:2]]
    require([sha(b) for b in raw]==plan["row_hashes"],"dataset changed")
    train,val=[[json.loads(l) for l in b.splitlines()] for b in raw]
    encoded,counts=encode_splits(train,val,adapter)
    require(counts==plan["counts"],"token counts changed")
    print("R7_PREFLIGHT_PASS",json.dumps(counts),flush=True)
    return plan,encoded


def binding(data, run):
    runner.check_gpu_report(data,runner.gpu_identity())
    return dict(schema=SCHEMA,plan_sha256=durable.digest(data/"run-plan.json"),
                gpu_sha256=durable.digest(data/"gpu-preflight.json"), output=str(run),
                scope="R7 bounded open pilot only", production_release=False, sealed_evaluation=False)


def authorize(data, run, initial, opt_in):
    require(opt_in,"explicit --approve-r7-pilot required")
    record=dict(binding=binding(data,run),operator_opt_in=True)
    path=data/"operator-opt-in.json"
    if initial:
        require(not run.exists(),"existing run; do not restart")
        prep.write_once(path,canonical(record)+b"\n")
    else:
        require(path.is_file() and durable.read_json(path)==record,"missing or changed run authorization")
    return record


def fit(data,run,plan,encoded,adapter,initial,opt_in):
    from datasets import Dataset
    durable.require_durable_output(run)
    approved=authorize(data,run,initial,opt_in)
    if not initial:
        require((run/"probe-sealed.json").is_file(),"recovery probe missing")
        receipt=durable.read_json(run.parent/(run.name+"-probe-time.json"))
        require(receipt["step"]==5 and 0<receipt["seconds"]<=300,"missing or excessive recovery interval; preserve checkpoint")
    model=runner.load_model(runner.snapshot(True),adapter.tokenizer)
    args=SimpleNamespace(**{k:SETTINGS[k] for k in ("steps","accum","lr","seed")},
                         resume=not initial,recovery_probe=initial)
    run_id=dict(schema=SCHEMA,runtime=plan["runtime"],runtime_profile=dict(profile=COGNITION_PROFILE,encoding=successor.ENCODING),
                model=trainer.BASE,revision=trainer.REVISION,settings=SETTINGS,
                authorization=sha(canonical(approved)),**runner.gpu_identity())
    trainer.fit(args,run,model,adapter.tokenizer,Dataset.from_list(encoded["train"]),
                Dataset.from_list(encoded["validation"]),run_id,plan["counts"])


def evaluate(data,run,stage,opt_in):
    import time
    approved=authorize(data,run,False,opt_in)
    rid=durable.read_json(run/"run-identity.json")
    require(rid["schema"]==SCHEMA and rid["authorization"]==sha(canonical(approved)) and rid["settings"]==SETTINGS,"run lineage mismatch")
    require(durable.read_json(run/"training-complete.json")["steps"]==SETTINGS["steps"] and (run/"recovery-observed.json").is_file(),"training/recovery incomplete")
    checkpoint=run/"trainer"/f"checkpoint-{SETTINGS['steps']}"
    path=run/"adapter"
    require(durable.checkpoint_valid(checkpoint,True) and durable.sealed_files_valid(path)
            and trainer.adapter_profile_matches(path,rid)
            and durable.read_json(path/"checkpoint-source.json")=={"sha256":durable.digest(checkpoint/durable.SEAL)},"invalid final adapter or checkpoint")
    key=dict(schema=SCHEMA,plan_sha256=durable.digest(data/"run-plan.json"),
             adapter_seal=durable.digest(path/durable.SEAL),revision=trainer.REVISION,
             validation_sha256=durable.digest(runner.VAL_SOURCE),decoding="greedy",max_new_tokens=512,
             environment=runner.gpu_identity())
    cases=evaluator.cases()
    folder=run/"open-evaluation"
    folder.mkdir(exist_ok=True)
    if stage=="compare":
        result=evaluator.compare(folder,key,cases)
        result["reference_loss"]={"base":durable.read_json(run/"baseline.json"),"adapted":durable.read_json(run/"after.json")["metrics"]}
        durable.atomic_json(folder/"comparison.json",result)
        print(json.dumps(result["counts"],ensure_ascii=False),flush=True)
        return
    from aram_chain.model import KananaAdapter
    from aram_chain.trained_model import TrainedKananaAdapter
    local=runner.snapshot(True)
    opts=dict(device="cuda",dtype="fp16",max_input_tokens=4096,max_new_tokens=512)
    adapter=KananaAdapter.from_local(local,**opts) if stage=="base" else TrainedKananaAdapter.from_artifacts(local,path,profile=COGNITION_PROFILE,**opts)
    mode_folder=folder/stage
    mode_folder.mkdir(exist_ok=True)
    for case in cases:
        dest=mode_folder/(case["id"]+".json")
        if dest.exists():
            old=durable.read_json(dest)
            require(old["identity"]==key and old["mode"]==stage,"stale evaluation")
            if old["status"]=="observed": continue
            dest.rename(dest.with_name(dest.stem+"-partial-"+uuid.uuid4().hex+".json"))
        def save(value):
            durable.atomic_json(dest,dict(value,identity=key,mode=stage))
        result=evaluator.rollout(case,adapter,save)
        print(stage,case["id"],result["committed"],"/",result["planned"],flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--stage",choices=("prepare","gpu","probe","resume","base","adapted","compare"),required=True)
    p.add_argument("--approve-r7-pilot",action="store_true")
    args=p.parse_args()
    setup(args.repo.resolve())
    root=args.root.resolve()
    data=root/"data"
    run=root/"runs"/"fp16-r16-s42-20steps"
    if args.stage!="prepare":
        runner.mounted_path(root)
        durable.require_durable_output(run)
    root.mkdir(parents=True,exist_ok=True)
    with (root/".pilot.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        snap=runner.snapshot()
        adapter=production.load_production_adapter(snap)
        if args.stage=="prepare":
            prepare(data,args.repo.resolve(),snap,adapter)
            return
        from training.aram_v2_four_theme_colab import compatible_writer
        durable.atomic_json=compatible_writer(durable.atomic_json,run)
        plan,encoded=load(data,adapter)
        if args.stage=="gpu":
            if (data/"gpu-preflight.json").exists():
                runner.check_gpu_report(data,runner.gpu_identity())
            else:
                runner.gpu_preflight(data,encoded,adapter)
        elif args.stage in ("probe","resume"):
            run.parent.mkdir(parents=True,exist_ok=True)
            fit(data,run,plan,encoded,adapter,args.stage=="probe",args.approve_r7_pilot)
        else:
            evaluate(data,run,args.stage,args.approve_r7_pilot)


if __name__=="__main__":
    main()
