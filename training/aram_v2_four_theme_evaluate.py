"""Matched base/adapter open-validation free rollouts. No training or external actions."""
import argparse
import json
import time
import uuid
from pathlib import Path

from aram_chain import Chain, ChainError, COGNITION_PROFILE, Policy, successor, require
from aram_chain.model import KananaAdapter
from aram_chain.trained_model import TrainedKananaAdapter
from aram_runtime import protocol_sft as durable
from training import aram_v2_four_theme_run as runner
from training import aram_v2_four_theme_prepare as prep
from training import aram_v2_exp1 as trainer

MODES=("base","adapted")
COMMANDS=successor.note_commands(Policy().commands+("note",))

def cases():
    source=json.loads(runner.VAL_SOURCE.read_text(encoding="utf-8"))
    require([c["id"] for c in source["cases"]]==list(runner.VAL_IDS),"validation identity")
    # Deliberately remove teacher targets and checks before the rollout.
    return [dict(id=c["id"],seed=c["seed"],inputs=[t["input"] for t in c["turns"]],
                 rubric=c["rubric"]) for c in source["cases"]]

def rollout(case,adapter,save=lambda value:None):
    result=dict(id=case["id"],status="running",planned=len(case["inputs"]),calls=[])
    chain=Chain(":memory:",policy=Policy(profile=COGNITION_PROFILE,commands=COMMANDS,max_seconds=180))
    try:
        chain.seed_cognition(**case["seed"])
        for i,external in enumerate(case["inputs"],1):
            # Fixed stimulus schedule, not an adaptive simulated conversation.
            # Respect lifecycle; don't force a finished/parked chain to continue.
            if chain.inspect()["lifecycle"]!="open":
                result["stop"]="model_lifecycle"
                break
            for key in chain.inspect()["pending"]:
                chain.acknowledge(key)
            for item in chain.take_outbox():
                if item["status"]=="queued":
                    chain.acknowledge_delivery(item["id"])
            if external:
                chain.user_event(external)
            ticket=chain.prepare(input_check=adapter.encode)
            messages=ticket.model_input()
            row=dict(turn=i,input=external,messages=messages,status="generating")
            result["calls"].append(row)
            save(result)
            started=time.monotonic()
            generated=adapter.generate(messages)
            row.update(output=generated.text,complete=generated.complete,
                       seconds=time.monotonic()-started)
            try:
                receipt=chain.submit(ticket,generated,input_check=adapter.encode,
                                     request_id=f"open-rollout/{case['id']}/{i}")
            except ChainError as e:
                row.update(status="rejected",error=str(e))
                result["stop"]="runtime_rejection"
                save(result)
                break
            row.update(status="committed",carry=receipt["carry"],receipts=receipt["receipts"],
                       lifecycle=chain.inspect()["lifecycle"],tendency=chain.tendency())
            save(result)
        result["status"]="observed"
        result["attempted"]=len(result["calls"])
        result["committed"]=sum(r["status"]=="committed" for r in result["calls"])
        result["unattempted"]=result["planned"]-result["attempted"]
        result["semantic_review"]="NOT SCORED"
        save(result)
        return result
    finally:
        chain.close()

def completed_adapter(run,plan,binding):
    identity=durable.read_json(run/"run-identity.json")
    require(identity["schema"]==runner.SCHEMA and identity["authorization"]==runner.hash_json(binding)
            and identity["runtime"]==plan["runtime"] and identity["settings"]==prep.SETTINGS
            and identity["model"]==trainer.BASE and identity["revision"]==trainer.REVISION,
            "run identity mismatch")
    require(durable.read_json(run/"training-complete.json")["steps"]==prep.SETTINGS["steps"],
            "training not complete")
    checkpoint=run/"trainer"/f"checkpoint-{prep.SETTINGS['steps']}"
    adapter=run/"adapter"
    require(durable.sealed_files_valid(checkpoint) and durable.sealed_files_valid(adapter)
            and trainer.adapter_profile_matches(adapter,identity)
            and durable.read_json(adapter/"checkpoint-source.json")=={"sha256":durable.digest(checkpoint/durable.SEAL)},
            "adapter or final checkpoint integrity failure")
    require((run/"recovery-observed.json").is_file(),"recovery observation missing")
    return adapter

def compare(evaluation,identity,source_cases):
    reports={}
    for mode in MODES:
        records=[]
        for case in source_cases:
            record=durable.read_json(evaluation/mode/(case["id"]+".json"))
            require(record["identity"]==identity and record["mode"]==mode
                    and record["id"]==case["id"] and record["status"]=="observed",
                    "incomplete or stale observation")
            records.append(record)
        reports[mode]=records
    pairs=[]
    for i,case in enumerate(source_cases):
        pair=dict(id=case["id"],rubric=case["rubric"])
        for mode in MODES:
            r=reports[mode][i]
            pair[mode]={k:r[k] for k in ("planned","attempted","committed","unattempted","calls")}
            pair[mode]["stop"]=r.get("stop")
        pairs.append(pair)
    return dict(schema="four-theme-open-comparison-v1",identity=identity,
                scope="fixed open stimuli, not adaptive user dialogue or sealed evaluation",
                counts={m:{k:sum(r[k] for r in reports[m]) for k in
                          ("planned","attempted","committed","unattempted")} for m in MODES},
                semantic_acceptance="NOT SCORED; review paired outputs against rubrics",
                pairs=pairs)

def evaluate(args):
    import fcntl
    root=runner.mounted_path(args.data)
    run=runner.mounted_path(args.output)
    require(not root.is_relative_to(run) and not run.is_relative_to(root),"separate data and run")
    local=runner.snapshot()
    from training import aram_v2_production as production
    from training import aram_v2_approval as approval
    tok=production.load_production_adapter(local)
    plan,rows,_=runner.load_bundle(root,tok)
    authority=approval.Authority(root,args.policy,args.policy_sha256)
    binding=runner.authorize(root,authority,rows,run,Path(args.fault_receipt).resolve())
    adapter_path=completed_adapter(run,plan,binding)
    identity=dict(plan_sha256=durable.digest(root/"run-plan.json"),
                  adapter_seal=durable.digest(adapter_path/durable.SEAL),
                  validation_source_sha256=durable.digest(runner.VAL_SOURCE),
                  evaluator_sha256=durable.digest(Path(__file__)),
                  loader_sha256=durable.digest(Path(__file__).resolve().parents[1]/"aram_chain/trained_model.py"),
                  base_revision=trainer.REVISION,decoding="greedy",max_new_tokens=512,
                  environment=runner.gpu_identity())
    source_cases=cases()
    evaluation=run/"open-evaluation"
    # Same run lock as optimization; prevent concurrent writer.
    with (run.parent/(run.name+".lock")).open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        evaluation.mkdir(exist_ok=True)
        if args.compare:
            report=compare(evaluation,identity,source_cases)
            report["reference_loss"]={"base":durable.read_json(run/"baseline.json"),
                                      "adapted":durable.read_json(run/"after.json")["metrics"]}
            durable.atomic_json(evaluation/"comparison.json",report)
            print(json.dumps(report["counts"],ensure_ascii=False),flush=True)
            return
        folder=evaluation/args.mode
        folder.mkdir(exist_ok=True)
        model_local=runner.snapshot(True)
        opts=dict(device="cuda",dtype="fp16",max_input_tokens=4096,max_new_tokens=512)
        if args.mode=="base":
            adapter=KananaAdapter.from_local(model_local,**opts)
        else:
            adapter=TrainedKananaAdapter.from_artifacts(model_local,adapter_path,
                                                        profile=COGNITION_PROFILE,**opts)
        for case in source_cases:
            path=folder/(case["id"]+".json")
            if path.exists():
                old=durable.read_json(path)
                require(old["identity"]==identity and old["mode"]==args.mode,"stale evaluation; preserve evidence")
                if old["status"]=="observed":
                    continue
                # Retry interrupted histories from the same seed; retain partial output.
                path.rename(folder/(case["id"]+"-partial-"+uuid.uuid4().hex+".json"))
            def save(value):
                durable.atomic_json(path,dict(value,identity=identity,mode=args.mode))
            result=rollout(case,adapter,save)
            print(args.mode,case["id"],result["committed"],"/",result["planned"],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("data","output","policy","policy-sha256","fault-receipt"):
        p.add_argument("--"+name,required=True)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--mode",choices=MODES)
    group.add_argument("--compare",action="store_true")
    evaluate(p.parse_args())

if __name__=="__main__":
    main()
