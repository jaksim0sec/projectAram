"""Replay the public commissioning candidates without weights, review signatures or training."""
import argparse
from collections import Counter
from pathlib import Path
from training import aram_v2_production as p


def run(root, tokenizer_path, *, profile="v1"):
    adapter=p.load_production_adapter(tokenizer_path)
    directory=p.ROOT/"docs/training/pilot-preview"
    if profile == "v1":
        bundles=[p.load(path) for path in sorted(directory.glob("score-owner-*.json"))]
        bundles.extend(p.load(directory/"commissioning-eight.json"))
    elif profile == p.PSM_FIXTURE_PROFILE:
        bundles=p.load(directory/"psm-title-history.json")
    else:
        raise ValueError("unknown commissioning profile")
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=False)
    allocation={"schema":"aram-author-orders-v1","stage":"batch","slots":[b["slot"] for b in bundles]}
    families={b["source"]["family"]:"train" for b in bundles}
    orders=p.pilot.assignments(allocation,families,p.CONTRACT["registry"])
    p.write(root/"allocation.json",allocation)
    plan=dict(schema=p.VERSION,dataset_id="fixture-commissioning-"+profile,version=profile,runtime_files=p.trainer.fingerprint(),
              model_repo=p.trainer.BASE,model_revision=p.trainer.REVISION,tokenizer_sha256=p.tokenizer_identity(),
              author_ids=["fixture-author"],reviewer_ids=["unassigned-reviewer"],training_authorized=False,
              allocation_review=p.artifact(root,root/"allocation.json"),fixtures=[],
              split_manifest=[dict(family=f,split=split) for f,split in families.items()])
    for bundle in bundles:
        s=bundle["source"];tid=s["trajectory_id"]
        p.pilot.check_source(s,orders)
        path=root/"fixtures"/(tid+".json")
        p.write(path,bundle["world"])
        plan["fixtures"].append(dict(id=tid,artifact=p.artifact(root,path),source="public authoring preview",
                                     rights="synthetic",privacy_status="cleared"))
        p.write(root/"source"/(tid+".json"),s)
    p.write(root/"plan.json",plan)
    counts=Counter()
    table=[]
    for bundle in bundles:
        s=bundle["source"];tid=s["trajectory_id"]
        replay_path=p.replay(root,root/"source"/(tid+".json"),adapter)
        replay=p.load(replay_path)
        p.pilot.check_replay(s,replay,orders[tid],p.CONTRACT["allocation"]["length_bins"])
        if profile == p.PSM_FIXTURE_PROFILE:
            check_title_history(root, s, replay)
        for op,record in zip(s["operations"],replay["operations"]):
            if op["op"]!="invoke":continue
            counts[op["purpose"]]+=1
            # The existing encoder checks its internal transport envelope. The
            # temporary preflight row is never written, signed or exported.
            row=dict(role="cognition",review="accepted",id=tid+"-"+op["call_id"],family=s["family"],
                     replay_sha256=p.artifact(root,replay_path)["sha256"],messages=record["messages"],
                     target=record["target"],commands=s["policy"]["commands"])
            encoded=p.trainer.encode(adapter,row,4608)
            table.append(dict(trajectory_id=tid,family=s["family"],scenario=bundle["slot"]["scenario"],
                              chain=bundle["slot"]["chain"],call_id=op["call_id"],purpose=op["purpose"],
                              replay=p.artifact(root,replay_path),operation_index=record["index"],
                              input_tokens=len(adapter.encode(record["messages"])),
                              completion_tokens=sum(x!=-100 for x in encoded["labels"])))
    report=dict(profile=profile,trajectories=len(bundles),families=families,call_counts=dict(counts),observations=table,
                structural_status="PASS",semantic_review="pending independent review",training_authorized=False)
    p.write(root/"commissioning-report.json",report)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path,help="New directory for the inspectable replay")
    parser.add_argument("--profile",choices=("v1",p.PSM_FIXTURE_PROFILE),default="v1")
    args=parser.parse_args()
    report=run(args.out,args.tokenizer,profile=args.profile)
    print(report["trajectories"],report["call_counts"],args.out/"commissioning-report.json")
