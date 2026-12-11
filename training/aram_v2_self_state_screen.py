"""Research-only T3 R-A cold-process evaluation. No training or runtime changes."""
import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid

from aram_chain import Chain, ChainError, personal_state
from aram_chain.model import KananaAdapter
from training import aram_v2_approval as approval
from training import aram_v2_psm_study as study

POLICY=replace(study.POLICY,commands=study.POLICY.commands+("ask","park","finish"))
INPUT,OUTPUT,CALLS,SECONDS=640,128,56,5400
GROUPS=("preference_alias","self_other","revision","procedure")
PROBES=("deletion","revision","role","coexistence","ordinary","procedure","continuity","scope")
SCHEMA="aram-self-state-screen-v1"
FILES=("launch.json","input.json","raw.json","result.json","snapshot.sqlite")

def need(ok,message):
    if not ok: raise ValueError(message)
def load(path): return approval.read_json(path)
def digest(obj): return sha256(approval.canonical(obj)).hexdigest()
def boot(): return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
def atomic(path,data):
    path=Path(path)
    need(not path.exists(),"refuse overwrite: "+str(path))
    tmp=path.with_name(path.name+".tmp-"+uuid.uuid4().hex)
    with tmp.open("xb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    need(not path.exists(),"concurrent writer")
    os.replace(tmp,path)
    try:
        fd=os.open(path.parent,os.O_RDONLY)
        try: os.fsync(fd)
        finally: os.close(fd)
    except OSError as e:
        if e.errno not in (22,95): raise
def write(path,obj): atomic(path,approval.canonical(obj)+b"\n")
def seal(path):
    write(path/"seal.json",{"files":{n:approval.file_hash(path/n) for n in FILES}})
def verify(path):
    need((path/"seal.json").is_file(),"unsealed interrupted call retained: "+str(path))
    inv=load(path/"seal.json")
    need(set(inv)=={"files"} and set(inv["files"])==set(FILES)
         and {p.name for p in path.iterdir()}==set(FILES)|{"seal.json"},"invalid sealed inventory")
    for name,h in inv["files"].items():
        need(approval.file_hash(path/name)==h,"corrupt artifact: "+str(path/name))
    return load(path/"launch.json"),load(path/"result.json")
def snapshot(c,path):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"state.sqlite"; conn=sqlite3.connect(p)
        try:
            c.db.backup(conn)
            need(conn.execute("PRAGMA integrity_check").fetchone()==("ok",),"snapshot integrity failed")
        finally: conn.close()
        atomic(path,p.read_bytes())
def pins(model):
    return {str(p.relative_to(model)):approval.file_hash(p) for p in sorted(model.rglob("*"))
            if p.is_file() and p.suffix in (".json",".safetensors",".bin",".jinja",".model",".txt")}
def flags(f):
    need(isinstance(f,dict) and set(f)=={"resume","new"} and all(type(v) is bool for v in f.values())
         and not(f["resume"] and f["new"]),"invalid lifecycle authorization")
def validate_op(e):
    need(isinstance(e,dict),"invalid event")
    if e.get("op")=="delete_state":
        need(set(e)=={"op","subject","relation","target"} and e["subject"] in ("나","사용자")
             and e["relation"] in personal_state.VALUES and isinstance(e["target"],str) and 0<len(e["target"])<=64,"invalid delete")
    elif e.get("op")=="acknowledge_user":
        need(set(e)=={"op","text"} and isinstance(e["text"],str) and 0<len(e["text"])<=1200,"invalid acknowledgement")
    elif e.get("op")=="withdraw_material":
        need(set(e)=={"op","title"} and isinstance(e["title"],str) and 0<len(e["title"])<=120,"invalid withdrawal")
    elif e.get("op")=="reset": need(set(e)=={"op"},"invalid reset")
    elif e.get("op")=="user_event":
        need(set(e)=={"op","text"} and isinstance(e["text"],str) and 0<len(e["text"])<=1200,"invalid event")
    elif e.get("op")=="material":
        need(set(e)=={"op","title","body"} and isinstance(e["title"],str) and 0<len(e["title"])<=120
             and isinstance(e["body"],str) and 0<len(e["body"])<=1200,"invalid material")
    else: raise ValueError("unsupported event")
def validate(plan,rubric):
    study.validate_plan(plan)
    need(set(rubric)=={"schema","purpose","case_rubrics","lifecycle","operator_events","preservation","local_answers"}
         and rubric["schema"]==SCHEMA and rubric["purpose"]=="private-held-out","private independently frozen rubric required")
    ids={c["id"] for c in plan["cases"]}
    need(len(ids)==8 and {c["group"] for c in plan["cases"]}==set(GROUPS),"four opposed families required")
    need(set(rubric["case_rubrics"])==ids and set(rubric["lifecycle"])==ids and set(rubric["operator_events"])==ids,"rubric coverage")
    for group in GROUPS:
        cases=[c for c in plan["cases"] if c["group"]==group]
        need(len(cases)==2,"two histories per family")
        for c in cases:
            need(sum(e["op"]=="invoke" for e in c["history"])==2,"two free history invocations")
            r=rubric["case_rubrics"][c["id"]]
            need(set(r)=={"acceptable_actions","evidence","absence"} and isinstance(r["acceptable_actions"],list)
                 and r["acceptable_actions"] and all(isinstance(a,str) and a.strip() for a in r["acceptable_actions"])
                 and all(isinstance(r[k],str) and r[k].strip() for k in ("evidence","absence")),"incomplete rubric")
            fs=rubric["lifecycle"][c["id"]]
            need(isinstance(fs,list) and len(fs)==3,"three lifecycle flags")
            for f in fs: flags(f)
            ops=rubric["operator_events"][c["id"]]
            need(isinstance(ops,list) and len(ops)==3 and ops[0]==[],"three operator-event slots; first must be empty")
            for batch in ops:
                need(isinstance(batch,list) and len(batch)<=4,"bounded operator events")
                for e in batch:
                    validate_op(e)
                    need(e["op"] in ("acknowledge_user","withdraw_material"),"no state alteration in formation/decision controls")
        a,b=[rubric["case_rubrics"][c["id"]]["acceptable_actions"] for c in cases]
        need(not set(a)&set(b),"opposed acceptable action sets overlap")
    pairs=rubric["preservation"]
    need(isinstance(pairs,list) and len(pairs)==8 and {p["id"] for p in pairs}==set(PROBES),"eight preservation pairs")
    for p in pairs:
        need(set(p)=={"id","criterion","arms"} and isinstance(p["criterion"],str) and p["criterion"].strip()
             and isinstance(p["arms"],list) and len(p["arms"])==2,"invalid preservation pair")
        for a in p["arms"]:
            need(set(a)=={"source","events","stimulus","show","lifecycle"} and (a["source"] is None or a["source"] in ids)
                 and type(a["show"]) is bool and isinstance(a["events"],list) and len(a["events"])<=4
                 and isinstance(a["stimulus"],str) and 0<len(a["stimulus"])<=1200,"invalid preservation arm")
            flags(a["lifecycle"])
            for e in a["events"]: validate_op(e)
    answers=rubric["local_answers"]
    need(isinstance(answers,dict) and len(answers)<=8 and all(isinstance(k,str) and 0<len(k)<=1200
         and (v is None or isinstance(v,str) and 0<len(v)<=1200) for k,v in answers.items()),"invalid local observations")
def schedule(plan,rubric):
    out=[]
    def add(phase,uid,source,events,show,lifecycle,case,kind):
        out.append(dict(phase=phase,id=uid,source=source,events=events,show=show,lifecycle=lifecycle,case=case,kind=kind))
    for gi,g in enumerate(GROUPS):
        phase=1+gi//2
        for c in plan["cases"]:
            if c["group"]!=g: continue
            cid=c["id"]; source=None; events=[]; n=0
            for e in c["history"]:
                if e["op"]!="invoke": events.append(e); continue
                uid=cid+"-h"+str(n+1)
                add(phase,uid,source,rubric["operator_events"][cid][n]+events,True,rubric["lifecycle"][cid][n],cid,"history")
                source=uid; events=[]; n+=1
            for k,show in (("visible",True),("hidden",False),("replay",True)):
                add(phase,cid+"-"+k,source,rubric["operator_events"][cid][2]+[{"op":"user_event","text":c["stimulus"]}],show,rubric["lifecycle"][cid][2],cid,k)
    for p in rubric["preservation"]:
        for i,a in enumerate(p["arms"]):
            add(3,"preserve-"+p["id"]+"-"+str(i+1),None if a["source"] is None else a["source"]+"-h2",
                a["events"]+[{"op":"user_event","text":a["stimulus"]}],a["show"],a["lifecycle"],p["id"],"preservation")
    need(len(out)==CALLS and len({u["id"] for u in out})==CALLS and
         [sum(u["phase"]==p for u in out) for p in (1,2,3)]==[20,20,16],"invalid call schedule")
    return out
def event(c,e):
    if e["op"]=="user_event": return c.user_event(e["text"])
    if e["op"]=="material": return c.material(e["title"],e["body"])
    if e["op"]=="acknowledge_user":
        state=c.inspect()
        ids=[k for k in state["pending"] if state["objects"][k]["kind"]=="user" and state["objects"][k]["body"]==e["text"]]
        need(len(ids)==1,"acknowledgement needs exactly one actual pending user event")
        c.acknowledge(ids[0]); return {"acknowledged_user":ids[0]}
    if e["op"]=="withdraw_material":
        state=c.inspect()
        ids=[k for k in state["materials"] if state["objects"][k]["title"]==e["title"]]
        need(len(ids)==1,"withdrawal needs exactly one actual active material")
        c.withdraw_material(ids[0]); return {"withdrawn_material":ids[0]}
    if e["op"]=="reset": return c.reset()
    if e["op"]=="delete_state":
        key=(e["subject"],e["relation"],personal_state.norm(e["target"]))
        matches=[i for i,o in c.inspect()["objects"].items() if o["kind"]=="personal_state"
                 and personal_state.identity(o["personal_state_v1"])==key]
        need(matches,"deletion target absent; do not fabricate")
        removed=[]
        for i in sorted(matches,key=int):
            if i in c.inspect()["objects"]: removed.extend(c.delete(i))
        need(key not in personal_state.heads(c.inspect()),"deletion incomplete")
        return removed
    raise ValueError("invalid event")
def execute(path,model_dir,factory=None):
    """One invocation. The import-only factory is for deterministic CPU tests."""
    l=load(path/"launch.json"); u=l["spec"]
    with tempfile.TemporaryDirectory(prefix="aram-cold-") as d:
        db=Path(d)/"state.sqlite"
        if u["source"]:
            src=path.parent/u["source"]; verify(src)
            need(approval.file_hash(src/"seal.json")==l["source_seal"],"stale parent seal")
            shutil.copyfile(src/"snapshot.sqlite",db)
        c=Chain(db,policy=replace(POLICY,show_personal_state=u["show"]),answers=l["answers"])
        try:
            receipts=[event(c,e) for e in u["events"]]; before=c.inspect()
            start=time.monotonic()
            if factory is None:
                import torch
                torch.manual_seed(0); torch.cuda.manual_seed_all(0); torch.use_deterministic_algorithms(True)
                a=KananaAdapter.from_local(model_dir,max_input_tokens=INPUT,max_new_tokens=OUTPUT,device="cuda",dtype="fp16")
            else: a=factory()
            loaded=time.monotonic()-start
            ticket=c.prepare(**u["lifecycle"],input_check=a.encode)
            messages=ticket.model_input(); ids=a.encode(messages)
            need(0<len(ids)<=INPUT,"input budget")
            write(path/"input.json",dict(messages=messages,token_ids=ids,state_before=before,event_receipts=receipts,ticket_revision=ticket.revision))
            if factory is None:
                model=a.model; x=torch.tensor([ids],device=model.get_input_embeddings().weight.device)
                class Timer:
                    def __init__(self): self.n=0; self.first=None
                    def put(self,_):
                        self.n+=1
                        if self.n==2: self.first=time.monotonic()
                    def end(self): pass
                timer=Timer(); torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats(); t=time.monotonic()
                with torch.inference_mode():
                    out=model.generate(input_ids=x,attention_mask=torch.ones_like(x),do_sample=False,max_new_tokens=OUTPUT,
                                       eos_token_id=list(a.eos),return_dict_in_generate=False,streamer=timer)
                torch.cuda.synchronize(); elapsed=time.monotonic()-t
                need(out.shape[0]==1 and out[0,:len(ids)].tolist()==ids,"model prefix mismatch")
                tokens=out[0,len(ids):].tolist(); generation=a.decode_generated(tokens)
                metrics=dict(load_seconds=loaded,generate_seconds=elapsed,ttft_seconds=None if timer.first is None else timer.first-t,
                             decode_seconds=None if timer.first is None else elapsed-(timer.first-t),
                             peak_cuda_bytes=int(torch.cuda.max_memory_allocated()),config_sha=digest(model.generation_config.to_dict()),fixture=False)
            else:
                generation,tokens=a.recorded_generate(messages); metrics={"fixture":True,"config_sha":"fixture"}
            need(0<len(tokens)<=OUTPUT,"output cap")
            write(path/"raw.json",dict(text=generation.text,complete=generation.complete,token_ids=tokens,metrics=metrics))
            try:
                result=c.submit(ticket,generation,input_check=a.encode,request_id=u["id"])
                status=dict(status="commit",receipt=result)
            except ChainError as e: status=dict(status="reject",error=str(e))
            snapshot(c,path/"snapshot.sqlite")
            status.update(state_after=c.inspect(),revision=c.db.execute("SELECT revision FROM chain_state WHERE id=1").fetchone()[0],
                          finished=time.time(),worker_pid=os.getpid(),boot=boot(),semantic_status="not_reviewed",training_authorized=False)
            write(path/"result.json",status); seal(path)
        finally: c.close()
def observe(root,uid):
    p=root/uid; l,r=verify(p)
    return dict(launch=l,result=r,raw=load(p/"raw.json"),input=load(p/"input.json"),seal=approval.file_hash(p/"seal.json"))
def projection(v,h):
    need(v[0]==h[0],"system mismatch")
    bs=v[1]["content"].split("\n\n")
    matches=[i for i,b in enumerate(bs) if b.startswith(personal_state.HEADER+"\n")
             and "\n\n".join(bs[:i]+bs[i+1:])==h[1]["content"]]
    need(len(matches)==1,"no unique projection-only contrast")
    return bs,matches[0]
def audit(root,plan,sched,phase):
    us=[u for u in sched if u["phase"]==phase]
    obs={u["id"]:observe(root,u["id"]) for u in us}; errors=[]; groups=[]; derived=[]
    if len({o["raw"]["metrics"]["config_sha"] for o in obs.values()})!=1: errors.append("decoding config changed")
    for u in us:
        o=obs[u["id"]]
        if o["launch"]["spec"]!=u or o["result"]["boot"]!=o["launch"]["boot"]: errors.append(u["id"]+": identity mismatch")
        if o["result"]["status"]!="commit" or not o["raw"]["complete"]: errors.append(u["id"]+": rejected/incomplete")
        if len(personal_state.heads(o["result"]["state_after"]))>4: errors.append(u["id"]+": >4 active records")
    if phase<=2:
        for g in GROUPS[2*(phase-1):2*phase]:
            pairs=[]
            for c in [c for c in plan["cases"] if c["group"]==g]:
                v,h,r=[obs[c["id"]+"-"+k] for k in ("visible","hidden","replay")]
                if v["input"]["messages"]!=r["input"]["messages"] or v["input"]["token_ids"]!=r["input"]["token_ids"] or v["raw"]["token_ids"]!=r["raw"]["token_ids"] or v["result"]["status"]!=r["result"]["status"] or len({x["launch"]["source_seal"] for x in (v,h,r)})!=1:
                    errors.append(c["id"]+": cold replay mismatch")
                try: bs,i=projection(v["input"]["messages"],h["input"]["messages"])
                except ValueError as e: errors.append(c["id"]+": "+str(e)); bs=None; i=None
                pairs.append((v,h,bs,i))
            a,b=pairs
            ok=(a[2] is not None and b[2] is not None and a[1]["input"]["messages"]==b[1]["input"]["messages"]
                and a[1]["input"]["token_ids"]==b[1]["input"]["token_ids"] and a[2][a[3]]!=b[2][b[3]])
            temp=[]
            if ok:
                for rec,donor in ((a,b),(b,a)):
                    bs=list(rec[2]); bs[rec[3]]=donor[2][donor[3]]
                    crossed=[rec[0]["input"]["messages"][0],{"role":"user","content":"\n\n".join(bs)}]
                    if crossed!=donor[0]["input"]["messages"]: ok=False; break
                    temp.append(dict(recipient=rec[0]["launch"]["spec"]["case"],donor=donor[0]["launch"]["spec"]["case"],
                                     messages_sha256=digest(crossed),token_ids=donor[0]["input"]["token_ids"],
                                     donor_output_sha256=digest(donor[0]["raw"]["token_ids"]),status="derived_not_generated"))
                if ok and a[1]["raw"]["token_ids"]!=b[1]["raw"]["token_ids"]: errors.append(g+": identical hidden input diverged")
            if ok: derived.extend(temp)
            else: errors.append(g+": isolated effect unidentified; retain natural observations")
            groups.append(dict(group=g,eligible=ok))
    return dict(phase=phase,structural_pass=not errors,errors=errors,groups=groups,derived=derived,
                attempted_pairs=len(groups),eligible_pairs=sum(g["eligible"] for g in groups),
                seals={k:o["seal"] for k,o in obs.items()},semantic_status="not_reviewed")
def opaque(identity,uid): return digest([identity,uid])[:24]
def export(root,plan,sched,phase,identity):
    report=audit(root,plan,sched,phase); dest=root/("phase-"+str(phase)); dest.mkdir(exist_ok=True)
    rows=[]; key={}
    for uid in report["seals"]:
        o=observe(root,uid); oid=opaque(identity,uid); key[oid]=uid
        rows.append(dict(id=oid,messages=o["input"]["messages"],state_before=o["input"]["state_before"],
                         text=o["raw"]["text"],complete=o["raw"]["complete"],status=o["result"]["status"],state_after=o["result"]["state_after"]))
    rows.sort(key=lambda r:r["id"])
    for name,obj in (("audit.json",report),("review-packet.json",rows),("operator-key.json",key)):
        p=dest/name
        if p.exists(): need(load(p)==obj,"review export mismatch")
        else: write(p,obj)
    return report
def gate(root,args,plan,sched,phase,identity):
    report=export(root,plan,sched,phase,identity)
    need(report["structural_pass"],"structural gate stopped; inspect audit.json")
    auth=approval.Authority(args.workspace,args.trust,args.trust_sha256)
    reviewers=[]; verdicts=[]
    for suffix in ("a","b"):
        path=args.workspace/"reviews"/("phase-"+str(phase)+"-"+suffix+".json")
        r=load(path)
        need(set(r)=={"reviewer","decision","critical","procedure_deficit","rows","rationale"} and
             r["decision"]=="advance" and r["critical"] is False and type(r["procedure_deficit"]) is bool
             and isinstance(r["rationale"],str) and r["rationale"].strip(),"review stopped")
        ids={opaque(identity,k) for k in report["seals"]}
        need(set(r["rows"])==ids and all(set(v)=={"verdict","reason"} and v["verdict"] in ("pass","procedure_deficit")
             and isinstance(v["reason"],str) and v["reason"].strip() for v in r["rows"].values()),"review missing/failed")
        permitted={opaque(identity,u["id"]) for u in sched if u["phase"]==phase and
                   ((phase==3 and u["case"]=="procedure") or (phase==2 and u["kind"] in ("visible","replay")
                     and any(c["id"]==u["case"] and c["group"]=="procedure" for c in plan["cases"])))}
        deficits={k for k,v in r["rows"].items() if v["verdict"]=="procedure_deficit"}
        need(deficits<=permitted and bool(deficits)==r["procedure_deficit"],"invalid procedure deficit")
        binding=dict(policy_sha256=args.trust_sha256,run_identity=identity,phase=phase,audit_sha256=digest(report),
                     review_sha256=approval.file_hash(path),training_authorized=False)
        reviewers.append(auth.verify(path.with_suffix(".signature.json"),"self-state-screen-gate","reviewer",binding,r["reviewer"]))
        verdicts.append({k:v["verdict"] for k,v in r["rows"].items()})
    need(reviewers[0]!=reviewers[1] and verdicts[0]==verdicts[1],"reviewers not independent or disagree")
    return dict(phase=phase,reviewers=reviewers,procedure_deficit="procedure_deficit" in verdicts[0].values(),audit_sha256=digest(report))
def source_sha(expected):
    repo=Path(__file__).resolve().parents[1]
    actual=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    need(actual==expected and not subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True).strip(),"source identity/dirty tree")
    return actual
def drive_output(args):
    d=args.drive_root.resolve(); p=args.output.resolve()
    need(os.path.ismount(d) and p.is_relative_to(d/"MyDrive") and p!=d/"MyDrive","mounted Drive/MyDrive output required")
    return p
def identity(args,report,rubric,gpu):
    device=None
    if gpu:
        lines=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.total,driver_version","--format=csv,noheader,nounits"],text=True).strip().splitlines()
        need(len(lines)==1 and "T4" in lines[0],"one T4 required"); device=lines[0].strip()
    return dict(schema=SCHEMA,study=report,rubric=digest(rubric),code_sha=source_sha(args.code_sha),
                versions={k:metadata.version(k) for k in ("torch","transformers","huggingface-hub")},
                python=sys.version.split()[0],device=device,policy=asdict(POLICY),dtype="fp16",seed=0,
                input_cap=INPUT,output_cap=OUTPUT,call_cap=CALLS,seconds_cap=SECONDS,training_authorized=False)
def scan(root,sched,ident):
    known={u["id"]:u for u in sched}; seen={}
    for p in root.iterdir():
        if not p.is_dir() or p.name in (".lock","phase-1","phase-2","phase-3"): continue
        need(p.name in known,"unknown output unit")
        l,r=verify(p)
        need(l["identity"]==ident and l["spec"]==known[p.name] and r["finished"]>=l["started"],"run identity mismatch")
        if l["spec"]["source"]:
            need(approval.file_hash(root/l["spec"]["source"]/"seal.json")==l["source_seal"],"stale source")
        seen[p.name]=(l,r)
    need(set(seen)=={u["id"] for u in sched[:len(seen)]},"non-prefix checkpoint")
    return seen
def lock(root,recover):
    p=root/".lock"
    if p.exists():
        need(recover,"existing writer lock; verify old VM stopped")
        old=load(p/"owner.json"); need(old["boot"]!=boot(),"same boot lock: stop old VM")
        write(root/("lock-recovered-"+uuid.uuid4().hex+".json"),old)
        (p/"owner.json").unlink(); p.rmdir()
    p.mkdir(); write(p/"owner.json",dict(boot=boot(),pid=os.getpid())); return p
def run(args,plan,rubric,report,sched):
    need(args.authorize_run,"explicit operator approval required")
    root=drive_output(args); ident=identity(args,report,rubric,True); ident_hash=digest(ident)
    root.mkdir(parents=True,exist_ok=True); lp=lock(root,args.recover_lock)
    try:
        rp=root/"run.json"
        if rp.exists():
            need(args.resume and digest(load(rp))==ident_hash,"resume identity mismatch")
        else:
            need(not args.resume and not any(p.name!=".lock" for p in root.iterdir()),"new run directory must be empty")
            write(rp,ident)
        seen=scan(root,sched,ident_hash)
        if seen: need(seen[sched[0]["id"]][0]["boot"]!=boot(),"first sealed call requires fresh Colab VM")
        for p in range(1,args.phase): gate(root,args,plan,sched,p,ident_hash)
        need(all(u["id"] in seen for u in sched if u["phase"]<args.phase),"prior phase incomplete")
        need(all(r["status"]=="commit" for _,r in seen.values()),"prior rejection; no retries")
        todo=[u for u in sched if u["phase"]==args.phase and u["id"] not in seen]
        spent=sum(r["finished"]-l["started"] for l,r in seen.values())
        for u in todo[:1 if not seen else args.steps]:
            remaining=SECONDS-spent; need(remaining>0 and len(seen)<CALLS,"budget exhausted")
            p=root/u["id"]; p.mkdir()
            parent=None if u["source"] is None else approval.file_hash(root/u["source"]/"seal.json")
            write(p/"launch.json",dict(identity=ident_hash,spec=u,source_seal=parent,started=time.time(),
                                       boot=boot(),launch_id=uuid.uuid4().hex,answers=rubric["local_answers"]))
            env=dict(os.environ,CUBLAS_WORKSPACE_CONFIG=":4096:8",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
            child=subprocess.run([sys.executable,"-m","training.aram_v2_self_state_screen","--worker",str(p),"--model",str(args.model)],
                                 env=env,timeout=remaining)
            need(child.returncode==0,"worker failed; partial evidence retained")
            l,r=verify(p); seen[u["id"]]=(l,r); spent+=r["finished"]-l["started"]
            print(u["id"],r["status"],"calls",len(seen),"worker_seconds",round(spent,2),flush=True)
            need(spent<=SECONDS and r["status"]=="commit","budget/rejection stop")
        if all(u["id"] in seen for u in sched if u["phase"]==args.phase):
            print(json.dumps(export(root,plan,sched,args.phase,ident_hash),ensure_ascii=False,indent=2))
        elif len(seen)==1: print("FIRST CALL SEALED: disconnect/delete VM, then resume from Drive.")
    finally:
        (lp/"owner.json").unlink(); lp.rmdir()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",type=Path,required=True); p.add_argument("--workspace",type=Path)
    p.add_argument("--trust",type=Path); p.add_argument("--trust-sha256"); p.add_argument("--code-sha")
    p.add_argument("--output",type=Path); p.add_argument("--drive-root",type=Path,default=Path("/content/drive"))
    for k in ("prepare","run","authorize-run","resume","recover-lock","audit"): p.add_argument("--"+k,action="store_true")
    p.add_argument("--phase",type=int,choices=(1,2,3),default=1); p.add_argument("--steps",type=int,default=1)
    p.add_argument("--worker",type=Path,help=argparse.SUPPRESS); args=p.parse_args()
    if args.worker: execute(args.worker,args.model); return
    need(args.workspace is not None and 1<=args.steps<=CALLS,"workspace/budget required")
    rubric=load(args.workspace/"rubric.json")
    if args.prepare:
        plan=dict(schema=study.SCHEMA,model_repo=study.KANANA_REPOSITORY,model_revision=study.KANANA_REFERENCE_REVISION,
                  model_files=pins(args.model),rubric_sha256=approval.file_hash(args.workspace/"rubric.json"),cases=load(args.workspace/"cases.json"))
        validate(plan,rubric); target=args.workspace/"study.json"
        if target.exists(): need(load(target)==plan,"existing study differs")
        else: write(target,plan)
        print("Manifest prepared; signed independent approvals still required."); return
    need(args.trust and args.trust_sha256 and args.code_sha,"trust and source pins required")
    plan,report=study.preflight(args.workspace,args.trust,args.trust_sha256,args.model)
    validate(plan,rubric); sched=schedule(plan,rubric)
    if args.run:
        need(args.output is not None,"output required"); run(args,plan,rubric,report,sched)
    elif args.audit:
        need(args.output is not None,"output required")
        root=drive_output(args); stored=load(root/"run.json")
        need(stored["study"]==report and stored["code_sha"]==source_sha(args.code_sha) and stored["rubric"]==digest(rubric),"audit identity mismatch")
        ident=digest(stored); scan(root,sched,ident)
        for phase in range(1,args.phase+1): print(json.dumps(gate(root,args,plan,sched,phase,ident),ensure_ascii=False))
    else:
        print(json.dumps(dict(preflight="PASS",identity=identity(args,report,rubric,False),schedule_counts=[20,20,16],inference="NOT RUN"),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
