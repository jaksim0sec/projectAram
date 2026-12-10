"""Bounded personal-state comparison preparation. No model training or release.

A public example is a calibration case, not a sealed evaluation. Real execution
requires independent, externally pinned authority and local verified checkpoint.
"""
import argparse
import json
import re
from pathlib import Path
from aram_chain import Chain, ChainError, Policy, personal_state
from aram_chain.model import KANANA_REPOSITORY, KANANA_REFERENCE_REVISION, KananaAdapter
from aram_chain.state_pair import observe_pair
from training import aram_v2_approval as approval
from training import aram_v2_production as p

SCHEMA = "aram-psm-study-v1"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")
HEX = re.compile(r"[a-f0-9]{64}")
POLICY = Policy(commands=("read","remember","search","say","state"),max_calls=8)


def validate_case(case):
    p.require(set(case)=={"id","group","history","stimulus"} and
              all(isinstance(case[k],str) and ID.fullmatch(case[k]) for k in ("id","group")),
              "invalid study case")
    p.require(isinstance(case["stimulus"],str) and 0<len(case["stimulus"])<=1200,
              "invalid common stimulus")
    history=case["history"]
    p.require(isinstance(history,list) and 1<=len(history)<=12,"bounded history required")
    calls=0
    for e in history:
        p.require(isinstance(e,dict),"invalid history event")
        if e.get("op")=="invoke":
            p.require(set(e)=={"op"},"teacher target or hidden fields forbidden")
            calls+=1
        elif e.get("op")=="user_event":
            p.require(set(e)=={"op","text"} and isinstance(e["text"],str) and 0<len(e["text"])<=1200,
                      "invalid user history event")
        elif e.get("op")=="material":
            p.require(set(e)=={"op","title","body"} and isinstance(e["title"],str) and 0<len(e["title"])<=120
                      and isinstance(e["body"],str) and 0<len(e["body"])<=1200,"invalid local material")
        else:
            raise ValueError("unsupported study event")
    p.require(1<=calls<=4 and history[-1]["op"]=="invoke","one to four free history calls required")


def validate_plan(plan):
    p.require(set(plan)=={"schema","model_repo","model_revision","model_files","rubric_sha256","cases"} and
              plan["schema"]==SCHEMA and plan["model_repo"]==KANANA_REPOSITORY and
              plan["model_revision"]==KANANA_REFERENCE_REVISION,"wrong study/model contract")
    p.require(isinstance(plan["rubric_sha256"],str) and HEX.fullmatch(plan["rubric_sha256"]),"unbound rubric")
    files=plan["model_files"]
    p.require(isinstance(files,dict) and {"config.json","tokenizer.json","tokenizer_config.json"}<=set(files)
              and any(k.endswith((".safetensors",".bin")) for k in files),"missing checkpoint file pins")
    for k,v in files.items():
        q=Path(k)
        p.require(isinstance(k,str) and not q.is_absolute() and ".." not in q.parts and
                  isinstance(v,str) and HEX.fullmatch(v),"invalid checkpoint pin")
    cases=plan["cases"]
    p.require(isinstance(cases,list) and 2<=len(cases)<=40,"bounded matched plan required")
    groups={}
    ids=set()
    for case in cases:
        validate_case(case)
        p.require(case["id"] not in ids,"duplicate study case")
        ids.add(case["id"]); groups.setdefault(case["group"],[]).append(case)
    for arms in groups.values():
        p.require(len(arms)>=2 and len({a["stimulus"] for a in arms})==1 and
                  len({approval.canonical(a["history"]) for a in arms})==len(arms),
                  "different histories and identical group stimulus required")


def preflight(root, trust, trust_sha, model):
    """Only verify externally authored/signed inputs; do not create or sign keys."""
    root=Path(root).resolve(); model=Path(model).resolve()
    authority=approval.Authority(root,trust,trust_sha)
    path=root/"study.json"; plan=p.load(path); validate_plan(plan)
    p.require(approval.file_hash(root/"rubric.json")==plan["rubric_sha256"],"rubric changed")
    binding={"policy_sha256":trust_sha,"study_sha256":approval.file_hash(path),
             "rubric_sha256":plan["rubric_sha256"],"training_authorized":False}
    reviewer=authority.verify(root/"approvals"/"study-rubric.json","psm-study-rubric","reviewer",binding)
    owner=authority.verify(root/"approvals"/"study-owner.json","psm-study-owner","owner",
                           dict(binding,reviewer=reviewer))
    p.require(model.is_dir(),"local target checkpoint missing")
    actual={str(q.relative_to(model)):approval.file_hash(q) for q in sorted(model.rglob("*"))
            if q.is_file() and q.suffix in (".json",".safetensors",".bin",".jinja",".model",".txt")}
    p.require(actual==plan["model_files"],"local checkpoint identity mismatch")
    return plan,{"study_sha256":binding["study_sha256"],"rubric_sha256":binding["rubric_sha256"],
                 "reviewer":reviewer,"owner":owner,"model_files":actual,"training_authorized":False}


def run_case(case, adapter, out):
    """Record each free output and actual commit; no reference answer enters tickets.

    Each case uses a fresh database. A failed or interrupted attempt is kept,
    never overwritten or presented as a negative semantic score.
    """
    validate_case(case)
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    p.write(out/"case.json",case)
    c=Chain(out/"history.sqlite",policy=POLICY)
    try:
        n=0
        for event in case["history"]:
            if event["op"]=="user_event": c.user_event(event["text"]); continue
            if event["op"]=="material": c.material(event["title"],event["body"]); continue
            ticket=c.prepare(input_check=adapter.encode)
            messages=ticket.model_input()
            p.write(out/f"history-{n}-input.json",messages)
            generated=adapter.generate(messages)
            raw={"text":generated.text,"complete":generated.complete}
            p.write(out/f"history-{n}-raw.json",raw)
            try:
                result=c.submit(ticket,generated,input_check=adapter.encode,request_id=f"history-{n}")
                record={"status":"commit","result":result}
            except ChainError as exc:
                record={"status":"reject","error":str(exc)}
            record["state"]=[row for _,row in personal_state.heads(c.inspect()).values()]
            p.write(out/f"history-{n}-result.json",record)
            n+=1
        # Capture both raw probe outputs even if observe_pair later rejects parity.
        class RecordingAdapter:
            count=0
            def encode(self,messages):return adapter.encode(messages)
            def generate(self,messages):
                i=self.count; self.count+=1
                p.write(out/f"probe-{i}-input.json",messages)
                g=adapter.generate(messages)
                p.write(out/f"probe-{i}-raw.json",{"text":g.text,"complete":g.complete})
                return g
        result=observe_pair(c,RecordingAdapter(),case["stimulus"])
        result.update(case_id=case["id"],group=case["group"],semantic_status="not_reviewed",
                      training_authorized=False)
        p.write(out/"result.json",result)
        return result
    except Exception as exc:
        p.write(out/"failure.json",{"status":"execution_failed","error":str(exc),"type":type(exc).__name__})
        raise
    finally:c.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,required=True)
    parser.add_argument("--trust",type=Path,required=True)
    parser.add_argument("--trust-sha256",required=True)
    parser.add_argument("--model",type=Path,required=True)
    # The CLI deliberately only verifies prerequisites. Case execution is a
    # separate operator action under AGENTS durable-run gates.
    args=parser.parse_args()
    _,report=preflight(args.workspace,args.trust,args.trust_sha256,args.model)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
