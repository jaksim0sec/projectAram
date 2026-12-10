"""Replay the public commissioning candidates without weights, review signatures or training."""
import argparse
from collections import Counter
from pathlib import Path
from training import aram_v2_production as p


def run(root, tokenizer_path, *, profile="v1"):
    adapter=p.load_production_adapter(tokenizer_path)
    directory=p.ROOT/"docs/training/pilot-preview"
    if profile in ("v1", "revised-v1"):
        bundles=[p.load(path) for path in sorted(directory.glob("score-owner-*.json"))]
        bundles.extend(p.load(directory/"commissioning-eight.json"))
        originals={b["source"]["trajectory_id"]:b["source"] for b in bundles}
        if profile == "revised-v1":
            bundles=p.load(directory/"commissioning-revised.json")
    elif profile == p.PSM_FIXTURE_PROFILE:
        bundles=p.load(directory/"psm-title-history.json")
    elif profile == "compositional":
        bundles=p.load(directory/"compositional-preview.json")
    else:
        raise ValueError("unknown commissioning profile")
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=False)
    allocation={"schema":"aram-author-orders-v1","stage":"batch","slots":[b["slot"] for b in bundles]}
    families={b["source"]["family"]:"train" for b in bundles}
    orders=p.pilot.assignments(allocation,families,p.CONTRACT["registry"])
    p.write(root/"allocation.json",allocation)
    plan=dict(schema=p.VERSION,dataset_id="fixture-commissioning-"+profile,version=(p.PSM_FIXTURE_PROFILE if profile=="compositional" else "v1" if profile=="revised-v1" else profile),runtime_files=p.trainer.fingerprint(),
              model_repo=p.trainer.BASE,model_revision=p.trainer.REVISION,tokenizer_sha256=p.tokenizer_identity(),
              author_ids=["fixture-author"],reviewer_ids=["unassigned-reviewer"],training_authorized=False,
              allocation_review=p.artifact(root,root/"allocation.json"),fixtures=[],
              split_manifest=[dict(family=f,split=split) for f,split in families.items()])
    for bundle in bundles:
        s=bundle["source"];tid=s["trajectory_id"]
        if profile=="revised-v1":
            old=root/"prior"/(tid+"-r1.json")
            p.write(old,originals[tid])
            s["revision"]=2
            s["previous_revision"]=p.artifact(root,old)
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



def check_title_history(root, source, replay):
    """Verify transport and observed choice, not the semantic validity of authored preference."""
    from aram_chain import personal_state
    records={o["call_id"]:r for o,r in zip(source["operations"],replay["operations"]) if o["op"]=="invoke"}
    heads=lambda rec,side: personal_state.heads(p.load(p.resolve(root,rec[side])))
    history=source["history_profile"]
    assert not heads(records["open"],"before")
    assert not heads(records["interpret"],"before")
    expected={"positive":"긍정","negative":"부정","reversal":"긍정"}
    if history not in expected:
        assert not heads(records["interpret"],"after")
        assert not heads(records["reflect"],"after")
        assert "choose" not in records
        return
    key=("나","기호","창작 노트의 짧은 제목")
    assert heads(records["interpret"],"after")[key][1]["value"]==expected[history]
    if history=="reversal":
        assert heads(records["revise"],"before")[key][1]["value"]=="긍정"
        assert heads(records["revise"],"after")[key][1]["value"]=="미형성"
    value="미형성" if history=="reversal" else expected[history]
    assert heads(records["choose"],"before")[key][1]["value"]==value
    # Case-specific chronology oracle: the selected story title is not exposed
    # before the material read. Neither the pre-read thought nor handoff may
    # reference its exact words. The later negative arm has never read r2.
    assert "한 칸" not in records["choose"]["messages"][1]["content"]
    assert "한 칸" not in records["choose"]["target"]
    if history=="negative":
        assert "다른 글" not in records["reflect"]["target"]
    receipt=records["choose"]["result"]["receipts"][0]
    choices=[r for r in receipt["results"] if r["kind"]=="choice"]
    title="짧은 제목 후보" if history=="positive" else "설명형 제목 후보"
    assert len(choices)==1 and choices[0]["body"]==title
    assert {"짧은 제목 후보","설명형 제목 후보"} <= set(choices[0]["alternatives"])
    assert heads(records["reflect"],"after")[key][1]["value"]==value

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path,help="New directory for the inspectable replay")
    parser.add_argument("--profile",choices=("v1","revised-v1",p.PSM_FIXTURE_PROFILE,"compositional"),default="v1")
    args=parser.parse_args()
    report=run(args.out,args.tokenizer,profile=args.profile)
    print(report["trajectories"],report["call_counts"],args.out/"commissioning-report.json")
