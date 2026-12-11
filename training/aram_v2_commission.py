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
    elif profile == "lived-v1":
        bundles=p.load(directory/"lived-cognition-preview.json")
    else:
        raise ValueError("unknown commissioning profile")
    previous={b["source"]["trajectory_id"]:b["source"] for group in p.load(directory/"history"/"pre-voice-bundles.json") for b in group}
    root=Path(root).resolve()
    root.mkdir(parents=True,exist_ok=False)
    allocation={"schema":"aram-author-orders-v1","stage":"batch","slots":[b["slot"] for b in bundles]}
    families={b["source"]["family"]:"train" for b in bundles}
    orders=p.pilot.assignments(allocation,families,p.CONTRACT["registry"])
    p.write(root/"allocation.json",allocation)
    plan=dict(schema=p.VERSION,dataset_id="fixture-commissioning-"+profile,version=(p.PSM_FIXTURE_PROFILE if profile=="compositional" else "v1" if profile in ("revised-v1","lived-v1") else profile),runtime_files=p.trainer.fingerprint(),
              model_repo=p.trainer.BASE,model_revision=p.trainer.REVISION,tokenizer_sha256=p.tokenizer_identity(),
              author_ids=["fixture-author"],reviewer_ids=["unassigned-reviewer"],training_authorized=False,
              allocation_review=p.artifact(root,root/"allocation.json"),fixtures=[],
              split_manifest=[dict(family=f,split=split) for f,split in families.items()])
    for bundle in bundles:
        s=bundle["source"];tid=s["trajectory_id"]
        if profile=="revised-v1":
            old=root/"prior"/(tid+"-r1.json")
            p.write(old,originals[tid])
            prior=previous[tid]
            prior["revision"]=2
            prior["previous_revision"]=p.artifact(root,old)
            old2=root/"prior"/(tid+"-r2.json")
            p.write(old2,prior)
            s["revision"]=3
            s["previous_revision"]=p.artifact(root,old2)
        elif profile in (p.PSM_FIXTURE_PROFILE,"compositional"):
            old=root/"prior"/(tid+"-r1.json")
            p.write(old,previous[tid])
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
        if profile == "compositional":
            check_composition(root,s,replay)
        if profile == "lived-v1":
            check_lived(root,s,replay)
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
    if history=="positive":
        assert "불빛" in records["reflect"]["messages"][1]["content"]
    if history=="reversal":
        assert "불빛" in records["revise"]["messages"][1]["content"]
        assert "불빛" in records["reflect"]["messages"][1]["content"]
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


def check_composition(root, source, replay):
    """Case-specific causality/lineage oracles, not general semantic approval."""
    from aram_chain import personal_state
    recs={o["call_id"]:r for o,r in zip(source["operations"],replay["operations"]) if o["op"]=="invoke"}
    def state(cid, side):
        return p.load(p.resolve(root,recs[cid][side]))
    def results(cid):
        return recs[cid]["result"]["receipts"][0]["results"]
    if source["trajectory_id"]=="compose-memory-transfer":
        remembered=results("learn")[0]
        assert remembered["kind"]=="memory" and remembered["title"]=="비교 기준 구별"
        assert "기억에 남겼어" not in recs["learn"]["target"]
        assert remembered["title"] in recs["shift"]["messages"][1]["content"]
        assert remembered["title"] in recs["recall"]["messages"][1]["content"]
        assert any(r["ref"]==remembered["ref"] and r["kind"]=="memory" for r in results("recall"))
        assert results("read-memory")[0]["ref"]==remembered["ref"]
        assert "작은 상자와 적은 사람" in recs["apply"]["messages"][1]["content"]
        assert "낮은 의자와 적은 비용" in recs["apply"]["messages"][1]["content"]
    elif source["trajectory_id"]=="compose-owner-access":
        initial=personal_state.heads(state("interpret","before"))
        formed=personal_state.heads(state("interpret","after"))
        assert not initial and len(formed)==2
        assert formed[("나","소유","달빛 초안")][1]["value"]=="없음"
        assert formed[("사용자","소유","달빛 초안")][1]["value"]=="있음"
        assert personal_state.heads(state("transfer","after"))==formed
    elif source["trajectory_id"]=="compose-praise-evidence":
        assert "전달은 확인되지 않았어" in recs["transfer"]["messages"][1]["content"]
        assert "대기열에 넣었어" not in recs["respond"]["target"]
        assert not personal_state.heads(state("transfer","after"))
    else:
        raise AssertionError("unknown compositional fixture")


def check_lived(root, source, replay):
    """Observable authored changes; no naturalness or learned-effect approval."""
    recs={o["call_id"]:r for o,r in zip(source["operations"],replay["operations"]) if o["op"]=="invoke"}
    def snapshot(cid, side="after"):
        return p.load(p.resolve(root,recs[cid][side]))
    def results(cid):
        return recs[cid]["result"]["receipts"][0]["results"]
    tid=source["trajectory_id"]
    if tid=="lived-paper-shop":
        old=results("write")[0]
        assert old["kind"]=="memory" and old["title"]=="세상에서 제일 기막힌 수리점"
        assert results("reread")[0]["ref"]==old["ref"]
        assert results("revise")[0]["ref"]==old["ref"]
        def memory(cid,title):
            return next(o for o in snapshot(cid)["objects"].values() if o["kind"]=="memory" and o["title"]==title)
        before=memory("write",old["title"])
        after=memory("revise","단추에 씌운 우산")
        assert after["version"]==before["version"]+1 and after["body"]==before["body"]
        assert after["versions"][-1]["title"]==before["title"]
        assert memory("another","장화 속 단추")["body"]!=after["body"]
        assert "단추에 씌운 우산" in recs["another"]["messages"][1]["content"]
        assert "장화 속 단추" in recs["rest"]["messages"][1]["content"]
    elif tid=="lived-folded-thought":
        word=next(o for o in snapshot("play")["objects"].values() if o["kind"]=="word")
        assert word["title"]=="생각접기" and set(word["fields"])=={"내게"}
        after=next(o for o in snapshot("quiet")["objects"].values() if o["kind"]=="word")
        assert word==after
        assert "이제 안 할래" in recs["respond"]["messages"][1]["content"]
        assert "생각접기" in recs["respond"]["messages"][1]["content"]
    elif tid=="lived-explanation-feedback":
        def speech(cid):
            receipts = recs[cid]["result"]["receipts"]
            queued = [r["request"] for r in receipts
                      if r["action"] == "say" and r["status"] == "queued_not_delivered"]
            assert len(queued) == 1
            return queued[0]
        assert len(speech("repair"))<len(speech("first"))
        assert len(speech("transfer"))<len(speech("detail"))
        assert "오 이해함" in recs["transfer"]["messages"][1]["content"]
        assert "이번엔 좀 자세히" in recs["detail"]["messages"][1]["content"]
        assert all(recs[cid]["result"]["receipts"][0]["status"]=="queued_not_delivered" for cid in recs)
        for previous,following in (("first","repair"),("repair","transfer"),("transfer","detail")):
            outbox=snapshot(previous)["outbox"]
            sent=outbox[-1]["id"]
            assert outbox[-1]["status"]=="queued"
            assert any(o["id"]==sent and o["status"]=="operator-confirmed" for o in snapshot(following,"before")["outbox"])
        final_ack=replay["operations"][-1]
        assert final_ack["op"]=="acknowledge_delivery" and final_ack["status"]=="operator_ok"
        assert all(o["status"]=="operator-confirmed" for o in p.load(p.resolve(root,final_ack["after"]))["outbox"])
    else:
        raise AssertionError("unknown lived cognition case")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path,help="New directory for the inspectable replay")
    parser.add_argument("--profile",choices=("v1","revised-v1",p.PSM_FIXTURE_PROFILE,"compositional","lived-v1"),default="v1")
    args=parser.parse_args()
    report=run(args.out,args.tokenizer,profile=args.profile)
    print(report["trajectories"],report["call_counts"],args.out/"commissioning-report.json")
