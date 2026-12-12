"""V2 production contract mechanics. Local, non-training fixture mode only.

No generator, network provider, external delivery or model-weight access.
Production publication remains gated pending real tokenizer and independent review.
"""
from copy import deepcopy
import json
import os
import re
import shutil
import sqlite3
from contextlib import closing
import uuid
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from aram_chain import Chain, ChainError, Generation, Policy, appraisal, episode, _norm
from aram_chain import require
from training import aram_v2_exp1 as trainer, aram_v2_pilot as pilot
from training.aram_v2_dictionary import verify_refs, ARCHIVE_SHA256
from training.aram_v2_approval import Authority
from aram_runtime import protocol_sft as durable

ROOT=Path(__file__).resolve().parents[1]
CONTRACT_PATH=ROOT/"docs/training/ARAM_V2_PRODUCTION_CONTRACT.json"
CONTRACT=durable.read_json(CONTRACT_PATH)
VERSION=CONTRACT["version"]
PSM_FIXTURE_PROFILE="psm-fixture-v1"
PSM_SOURCE_VERSION="aram-v2-psm-fixture-v1"


def source_schema(plan):
    """Explicit fixture-only extension; never mutate the frozen v1 schema."""
    schema=CONTRACT["schemas"]["source"]
    if plan["version"]!=PSM_FIXTURE_PROFILE:
        return schema
    require(plan["dataset_id"].startswith("fixture-"),"PSM profile is fixture-only")
    schema=deepcopy(schema)
    schema["properties"]["schema"]["const"]=PSM_SOURCE_VERSION
    schema["properties"]["policy"]["properties"]["commands"]["items"]["enum"].append("state")
    return schema


def validate(value,schema,path="$"):
    """Strict implementation of the finite keyword subset in the frozen schema."""
    known={"type","const","enum","pattern","minimum","maximum","minLength","minItems","properties",
           "required","additionalProperties","items","oneOf","anyOf"}
    require(set(schema)<=known, f"{path}: unsupported schema keyword")
    if "const" in schema:
        require(type(value) is type(schema["const"]) and value==schema["const"],f"{path}: const")
    if "enum" in schema:
        require(any(type(value) is type(x) and value==x for x in schema["enum"]),f"{path}: enum")
    for name in ("oneOf","anyOf"):
        if name in schema:
            n=0
            for option in schema[name]:
                try:validate(value,option,path)
                except ValueError:continue
                n+=1
            require(n==1 if name=="oneOf" else n>=1,f"{path}: {name}")
    typ=schema.get("type")
    types={"object":dict,"array":list,"string":str,"integer":int,"boolean":bool,"null":type(None)}
    if typ is not None:
        require(typ in types and type(value) is types[typ],f"{path}: type")
    if "pattern" in schema:require(re.fullmatch(schema["pattern"],value) is not None,f"{path}: pattern")
    if "minimum" in schema:require(value>=schema["minimum"],f"{path}: minimum")
    if "maximum" in schema:require(value<=schema["maximum"],f"{path}: maximum")
    if "minLength" in schema:require(len(value)>=schema["minLength"],f"{path}: length")
    if "minItems" in schema:require(len(value)>=schema["minItems"],f"{path}: items")
    if type(value) is dict:
        props=schema.get("properties",{})
        require(set(schema.get("required",[]))<=set(value),f"{path}: required")
        for k,v in value.items():
            if k in props:validate(v,props[k],path+"."+k)
            else:
                extra=schema.get("additionalProperties",True)
                require(extra is not False,f"{path}: unknown field {k}")
                if isinstance(extra,dict):validate(v,extra,path+"."+k)
    if type(value) is list and "items" in schema:
        for i,v in enumerate(value):validate(v,schema["items"],f"{path}[{i}]")
    return value


def load(path):
    def unique(pairs):
        result={}
        for k,v in pairs:
            require(k not in result,"duplicate JSON key")
            result[k]=v
        return result
    def bad(x):raise ValueError("nonfinite JSON")
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique,parse_constant=bad)


def artifact(root,path):
    require(not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(root.resolve()),"artifact outside workspace")
    return {"path":path.relative_to(root).as_posix(),"sha256":durable.digest(path)}


def resolve(root,ref):
    p=root/ref["path"]
    require(not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),"artifact path escape")
    require(p.is_file() and durable.digest(p)==ref["sha256"],"artifact hash mismatch")
    return p


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    durable.atomic_json(path,value)


def fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


@contextmanager
def locked(root):
    # Read-only ticket/tokenizer probes also import this module on Windows.
    # A writer still requires flock before creating anything.
    import fcntl
    root.mkdir(parents=True,exist_ok=True)
    with (root/".writer.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def quarantine(path,root):
    q=root/"quarantine"
    q.mkdir(exist_ok=True)
    os.replace(path,q/(path.name+"-"+uuid.uuid4().hex))
    fsync_dir(q)
    fsync_dir(path.parent)


def publish(stage,dest):
    require(not dest.exists(),"published artifact already exists")
    for p in stage.rglob("*"):
        if p.is_file():
            with p.open("rb") as f:os.fsync(f.fileno())
    durable.seal_files(stage)
    fsync_dir(stage)
    os.replace(stage,dest)
    fsync_dir(dest.parent)


def check_plan(root,authority=None,*,include_orders=False):
    p=validate(load(root/"plan.json"),CONTRACT["schemas"]["plan"])
    require(p["version"]!=PSM_FIXTURE_PROFILE or p["dataset_id"].startswith("fixture-"),"PSM profile is fixture-only")
    if not p["dataset_id"].startswith("fixture-"):
        require(isinstance(authority,Authority) and authority.root==root.resolve(),"production requires externally pinned trust and owner plan receipt")
        authority.plan(root/"plan.json",p)
    require(p["runtime_files"]==trainer.fingerprint(),"runtime fingerprint mismatch")
    require(p["model_repo"]==trainer.BASE and p["model_revision"]==trainer.REVISION,"model identity mismatch")
    authors,reviewers=set(p["author_ids"]),set(p["reviewer_ids"])
    require(len(authors)==len(p["author_ids"]) and len(reviewers)==len(p["reviewer_ids"]) and not authors&reviewers,"review independence")
    splits={x["family"]:x["split"] for x in p["split_manifest"]}
    require(len(splits)==len(p["split_manifest"]),"duplicate family split")
    fixtures={}
    for f in p["fixtures"]:
        require(f["id"] not in fixtures and f["privacy_status"]=="cleared","fixture unavailable")
        fixtures[f["id"]]=load(resolve(root,f["artifact"]))
    assignment_path=resolve(root,p["allocation_review"])
    if not p["dataset_id"].startswith("fixture-"):
        orders=pilot.assignments(load(assignment_path),splits,CONTRACT["registry"])
        if include_orders:p["_orders"]=orders
    return p,splits,fixtures


def check_source(root,path,plan,splits,fixtures,ancestors=(),authority=None):
    schema=source_schema(plan)
    s=validate(load(path),schema)
    require(plan["version"]!=PSM_FIXTURE_PROFILE or "state" in s["policy"]["commands"],"PSM fixture requires state capability")
    require(s["author"] in plan["author_ids"] and s["family"] in splits,"unregistered author/family")
    if not plan["dataset_id"].startswith("fixture-"):
        require(isinstance(authority,Authority),"production source requires authority")
        authority.source(root/"plan.json",path,s)
    require(s["trajectory_id"] not in ancestors and len(ancestors)<32,"cyclic or too deep linked history")
    require(len(s["coverage_ids"])==len(set(s["coverage_ids"])),"duplicate declared coverage")
    if "_orders" in plan:pilot.check_source(s,plan["_orders"])
    verify_refs(root,s["dictionary_refs"])
    require(len(set(s["fixture_refs"]))==len(s["fixture_refs"]) and set(s["fixture_refs"])<=set(fixtures),"unknown fixture")
    require(s["revision"]==1 if s["previous_revision"] is None else s["revision"]>1,"revision lineage")
    if s["previous_revision"]:
        old=validate(load(resolve(root,s["previous_revision"])),schema)
        require(old["trajectory_id"]==s["trajectory_id"] and old["revision"]+1==s["revision"]
                and old["family"]==s["family"] and old["collection"]==s["collection"],"revision changed lineage")
    if s["parent"]:
        par=s["parent"]
        parent_path=resolve(root,par["source"])
        parent=check_source(root,parent_path,plan,splits,fixtures,ancestors+(s["trajectory_id"],),authority=authority)
        replay=validate(load(resolve(root,par["replay"])),CONTRACT["schemas"]["replay"])
        require(parent["trajectory_id"]==par["trajectory_id"]!=s["trajectory_id"] and parent["family"]==s["family"]
                and parent["collection"]==s["collection"] and replay["source"]==par["source"]
                and replay["final_snapshot"]==par["snapshot"] and replay["runtime_files"]==trainer.fingerprint(),
                "parent lineage mismatch")
        resolve(root,par["snapshot"])
        verify_journal(root,parent,par["source"],replay,authority=authority)
    keys=set();calls=set()
    for op in s["operations"]:
        typ=op["op"]
        if typ in ("material","user_event"):
            require(op["key"] not in keys and op["fixture_id"] in s["fixture_refs"],"unknown or repeated fixture event")
            keys.add(op["key"])
            payload={k:v for k,v in op.items() if k not in ("key","fixture_id")}
            require(payload in fixtures[op["fixture_id"]]["events"],"fixture event differs from reviewed source")
        elif typ=="invoke":
            require(op["call_id"] not in calls and not(op["new"] and op["resume"]),"invalid invocation identity")
            calls.add(op["call_id"])
            require(op["purpose"]=="diagnostic" or (op["complete"] and op["expected"]["status"]=="commit"),"invalid supervised/context call")
            require(op["purpose"]!="diagnostic" or op["expected"]["status"]=="reject","diagnostic must be rejection fixture")
        elif typ!="reopen":
            require(any({"op":typ,"locator":op["locator"],"authorization":op["fixture_authorization"]}
                        in fixtures[k].get("operator_actions",[]) for k in s["fixture_refs"]),"operator event not authorized by fixture")
    require(1<=len(calls)<=256 and len(s["operations"])<=1024,"fixture replay bound")
    questions=set()
    for ans in s["local_answers"]:
        require(ans["fixture_id"] in s["fixture_refs"] and ans["question"] not in questions,"invalid local answer")
        questions.add(ans["question"])
        require({"question":ans["question"],"answer":ans["answer"]} in fixtures[ans["fixture_id"]].get("answers",[]),"answer source mismatch")
    return s


def policy_for(s):
    p=s["policy"]
    combined=p["experience_profile"]=="episode-hv-v1"
    return Policy(commands=tuple(p["commands"]),max_calls=p["max_calls"],clock_mode=p["clock_mode"],
                  assessment_mode=p["assessment_mode"],experience_mode="combined" if combined else "off",
                  context_mode="conditioned" if combined else "off",episode_recall=combined)


class Recorder:
    """Capture actual relevance input; deliberately abstain, never admit q."""
    def __init__(self,adapter):
        self.adapter=adapter
        self.messages=[]
    def label_plan(self,*args,**kwargs):return self.adapter.label_plan(*args,**kwargs)
    def score_labels(self,messages,labels,**kwargs):
        self.messages.append(messages)
        return {"log_probs":{k:0.0 for k in labels}}


TOKENIZER_FILES={
    "chat_template.jinja":"b8ee6b31575eada17ebbe73d3f1ac65d3efde64f0a25ff922031dec7e1cae3e3",
    "config.json":"b20745cf6680cab720a708142b99d995455780d270783c9bbd7496443a8697a3",
    "generation_config.json":"8fb800a4ed31f6042adf130656f096b03af97fc935d8e360e93c01353d42262e",
    "tokenizer.json":"1c4be9ecf77c926456fb82d4cf07ff1218a91907f3408f44895d2b01e0f2b5ab",
    "tokenizer_config.json":"1cdee8fcd4f6209e07e6d9966c8a3ff2d738830d79475193e94e448e153ae2d5",
}

def tokenizer_identity():
    from hashlib import sha256
    return sha256(json.dumps(TOKENIZER_FILES,sort_keys=True).encode()).hexdigest()

def load_production_adapter(path):
    """Only the previously measured official tokenizer/config, no weight loader."""
    from transformers import AutoTokenizer,AutoConfig,GenerationConfig
    from types import SimpleNamespace
    from aram_chain.model import LocalTransformersAdapter
    path=Path(path).resolve()
    require(all((path/n).is_file() and durable.digest(path/n)==h for n,h in TOKENIZER_FILES.items()),
            "actual tokenizer artifact mismatch")
    tokenizer=AutoTokenizer.from_pretrained(path,trust_remote_code=False,local_files_only=True)
    config=AutoConfig.from_pretrained(path,trust_remote_code=False,local_files_only=True)
    generation=GenerationConfig.from_pretrained(path,local_files_only=True)
    adapter=LocalTransformersAdapter(SimpleNamespace(config=config,generation_config=generation),tokenizer)
    adapter.production_tokenizer_path=path
    return adapter

def check_adapter(plan,adapter):
    if plan["dataset_id"].startswith("fixture-"):return
    from aram_chain.model import LocalTransformersAdapter
    require(type(adapter) is LocalTransformersAdapter and hasattr(adapter,"production_tokenizer_path"),
            "production requires actual pinned tokenizer")
    path=adapter.production_tokenizer_path
    require(plan["tokenizer_sha256"]==tokenizer_identity() and
            all((path/n).is_file() and durable.digest(path/n)==h for n,h in TOKENIZER_FILES.items()),
            "production tokenizer pin mismatch")


def replay(root,source_path,adapter,*,authority=None):
    root=root.resolve()
    with locked(root):
        plan,splits,fixtures=check_plan(root,authority,include_orders=True)
        check_adapter(plan,adapter)
        s=check_source(root,source_path,plan,splits,fixtures,authority=authority)
        source_ref=artifact(root,source_path)
        base=root/"journal"/(s["trajectory_id"]+"-r"+str(s["revision"]))
        base.mkdir(parents=True,exist_ok=True)
        identity={"plan":artifact(root,root/"plan.json"),"source":source_ref,"pipeline":durable.digest(Path(__file__)),
                  "contract":durable.digest(CONTRACT_PATH),"runtime":trainer.fingerprint(),"tokenizer":plan["tokenizer_sha256"],
                  "trust_policy":authority.policy_hash if authority else None,
                  "source_signature":artifact(root,source_path.with_suffix(".signature.json")) if authority else None}
        ident=base/"identity.json"
        if ident.exists():require(load(ident)==identity,"replay identity changed")
        else:
            require(not any(base.iterdir()),"unidentified replay journal")
            write(ident,identity);fsync_dir(base)
        for p in base.glob(".pending-*"):quarantine(p,root)
        records=[];opportunities=[];keys={};previous=None
        policy=policy_for(s)
        answers={a["question"]:a["answer"] for a in s["local_answers"]}
        if s["parent"]:previous=resolve(root,s["parent"]["snapshot"])
        for i,op in enumerate(s["operations"]):
            dest=base/f"op-{i:04}"
            if dest.exists():
                require(durable.sealed_files_valid(dest),"committed operation corrupt; preserve and stop")
                saved=load(dest/"record.json")
                require(saved["index"]==i and saved["previous"]==(durable.digest(previous) if previous else None),"journal chain mismatch")
                records.append(saved["record"]);opportunities+=saved["scoring"];keys=saved["keys"]
                previous=dest/"chain.sqlite";continue
            require(not any(base.glob("op-*")) or all(int(p.name[3:])<i for p in base.glob("op-*")),"journal gap")
            stage=base/(".pending-"+str(i)+"-"+uuid.uuid4().hex)
            stage.mkdir()
            db=stage/"chain.sqlite"
            if previous:shutil.copyfile(previous,db)
            c=Chain(db,policy=policy,answers=answers)
            typ=op["op"];msg=target=complete=result=err=next_msg=req=None
            before=c.inspect()
            write(stage/"before.json",before)
            scored=[]
            status="operator_ok"
            try:
                if typ=="invoke":
                    req=s["trajectory_id"]+":"+str(s["revision"])+":"+op["call_id"]
                    target,complete=op["target"],op["complete"]
                    rec=Recorder(adapter)
                    try:
                        t=c.prepare(new=op["new"],resume=op["resume"],input_check=adapter.encode,_episode_adapter=rec)
                        msg=t.model_input()
                        result=c.submit(t,Generation(target,complete),request_id=req,input_check=adapter.encode)
                        status="commit"
                    except ChainError as exc:
                        status="reject";err=str(exc)
                    after=c.inspect()
                    require(status==op["expected"]["status"],"unexpected replay status")
                    if status=="reject":require(before==after,"rejection mutated state")
                    else:
                        expected=op["expected"]["receipt_expectations"]
                        actual=[{"action":r["action"],"status":r["status"]} for r in result["receipts"]]
                        require(actual==expected,"receipt oracle mismatch")
                        next_msg=c.prepare(resume=after["lifecycle"]=="parked",new=after["lifecycle"]=="closed",
                                           input_check=adapter.encode).model_input()
                        candidate=appraisal.candidate(after,_norm)
                        if candidate:
                            scored.append(("appraisal",candidate["identity"],candidate["sources"],candidate["bundle"]))
                        else:scored.append(("appraisal",None,[],None))
                        require(len(rec.messages)%2==0,"incomplete relevance pair")
                        for j in range(0,len(rec.messages),2):
                            pair=rec.messages[j:j+2]
                            body=json.loads(pair[0][1]["content"])
                            # Match exact rendered current episode to actual pre-call history.
                            eps=[ep for a,b in zip(before["history"],before["history"][1:])
                                 if (ep:=episode.derive(before,a,b)) and episode.render(before,ep)==body["episode"]]
                            require(len(eps)==1,"ambiguous relevance episode provenance")
                            ep=eps[0]
                            scored.append(("relevance",json.dumps(ep["locator"],ensure_ascii=False),ep["sources"],pair))
                        if not rec.messages:scored.append(("relevance",None,[],None))
                elif typ=="material":
                    keys[op["key"]]=c.material(op["title"],op["body"])
                elif typ=="user_event":
                    keys[op["key"]]=c.user_event(op["text"])
                elif typ=="reopen":
                    c.close();c=Chain(db,policy=policy,answers=answers)
                else:
                    loc=keys.get(op["locator"],op["locator"])
                    getattr(c,typ)(loc)
                after=c.inspect()
                write(stage/"after.json",after)
            except Exception as exc:
                write(stage/"failure.json",{"index":i,"op":typ,"error_type":type(exc).__name__,"error":str(exc),
                                           "source":source_ref,"status":status,"messages":msg,"result":result})
                fsync_dir(stage)
                raise
            finally:c.close()
            def future(name):
                return {"path":(dest/name).relative_to(root).as_posix(),"sha256":durable.digest(stage/name)}
            sc=[]
            for j,(role,loc,sources,payload) in enumerate(scored):
                oid=f"{op.get('call_id','event')}-{role}-{j}"
                ref=None
                if payload is not None:
                    write(stage/f"score-{j}.json",payload);ref=future(f"score-{j}.json")
                sc.append(dict(id=oid,role=role,status="eligible" if ref else "skip",locator=loc,
                               source_locators=[json.dumps(x,ensure_ascii=False) for x in sources],
                               reason="actual runtime opportunity" if ref else "no captured eligible opportunity",
                               actual_payload=ref))
            record=dict(index=i,op=typ,request_id=req,before=future("before.json"),after=future("after.json"),
                        status=status,messages=msg,target=target,complete=complete,result=result,error=err,
                        next_messages=next_msg,evidence_locators=[f"op:{i}:before",f"op:{i}:after"],no_effect=before==after)
            saved={"index":i,"previous":durable.digest(previous) if previous else None,"record":record,"scoring":sc,"keys":keys}
            write(stage/"record.json",saved)
            publish(stage,dest)
            previous=dest/"chain.sqlite";records.append(record);opportunities+=sc
        output=dict(schema=VERSION,source=source_ref,runtime_files=trainer.fingerprint(),
                    policy=json.loads(json.dumps(asdict(policy))),fixture_hashes={f["id"]:f["artifact"]["sha256"] for f in plan["fixtures"] if f["id"] in s["fixture_refs"]},
                    operations=records,scoring_opportunities=opportunities,final_snapshot=artifact(root,previous))
        validate(output,CONTRACT["schemas"]["replay"])
        if "_orders" in plan:pilot.check_replay(s,output,plan["_orders"][s["trajectory_id"]],CONTRACT["allocation"]["length_bins"])
        rp=root/"replay"/(s["trajectory_id"]+"-r"+str(s["revision"])+".json")
        if rp.exists():require(load(rp)==output,"published replay mismatch")
        else:write(rp,output);fsync_dir(rp.parent)
        return rp


def verify_journal(root,s,source_ref,r,*,authority=None):
    """Verify immutable replay provenance, including parent snapshots."""
    base=root/"journal"/(s["trajectory_id"]+"-r"+str(s["revision"]))
    ident=load(base/"identity.json")
    require(ident["source"]==source_ref==r["source"] and ident["plan"]==artifact(root,root/"plan.json")
            and ident["pipeline"]==durable.digest(Path(__file__)) and ident["contract"]==durable.digest(CONTRACT_PATH)
            and ident["runtime"]==r["runtime_files"]==trainer.fingerprint()
            and ident["trust_policy"]==(authority.policy_hash if authority else None)
            and ident["source_signature"]==(artifact(root,(root/source_ref["path"]).with_suffix(".signature.json")) if authority else None),"journal identity")
    require(len(s["operations"])==len(r["operations"]),"journal operation count")
    previous=resolve(root,s["parent"]["snapshot"]) if s["parent"] else None
    expected={};scoring=[]
    for i,(op,record) in enumerate(zip(s["operations"],r["operations"])):
        d=base/f"op-{i:04}"
        require(durable.sealed_files_valid(d),"invalid operation seal")
        saved=load(d/"record.json")
        require(saved["record"]==record and record["index"]==i and saved["index"]==i
                and saved["previous"]==(durable.digest(previous) if previous else None),"replay record/journal chain altered")
        previous=d/"chain.sqlite"
        scoring+=saved["scoring"]
        resolve(root,record["before"]);resolve(root,record["after"])
        if op["op"]=="invoke" and op["purpose"]=="supervised":
            require(record["status"]=="commit" and record["target"]==op["target"] and record["complete"],"invalid supervised replay")
            expected[op["call_id"]]=("call",record,record["evidence_locators"])
    require(scoring==r["scoring_opportunities"] and r["final_snapshot"]==artifact(root,previous),"scoring replay/final snapshot altered")
    for o in scoring:
        if o["status"]=="eligible":
            resolve(root,o["actual_payload"])
            require(o["id"] not in expected,"duplicate review item identity")
            expected[o["id"]]=(o["role"]+"_pair",o,o["source_locators"])
    return expected


def review_rows(root,source_path,replay_path,review_path,adapter,*,authority=None):
    plan,splits,fixtures=check_plan(root,authority,include_orders=True)
    check_adapter(plan,adapter)
    s=check_source(root,source_path,plan,splits,fixtures,authority=authority)
    r=validate(load(replay_path),CONTRACT["schemas"]["replay"])
    v=validate(load(review_path),CONTRACT["schemas"]["review"])
    require(r["source"]==v["source"]==artifact(root,source_path) and v["replay"]==artifact(root,replay_path),"review hash binding")
    require(r["runtime_files"]==trainer.fingerprint() and len(r["operations"])==len(s["operations"])
            and r["policy"]==json.loads(json.dumps(asdict(policy_for(s))))
            and r["fixture_hashes"]=={f["id"]:f["artifact"]["sha256"] for f in plan["fixtures"] if f["id"] in s["fixture_refs"]},"replay mismatch")
    require(v["author"]==s["author"] and v["reviewer"] in plan["reviewer_ids"] and v["reviewer"]!=s["author"]
            and (v["adjudicator"] is None or v["adjudicator"] in plan["reviewer_ids"]) and v["decision"]=="accepted","review independence/decision")
    if not plan["dataset_id"].startswith("fixture-"):
        authority.review(root/"plan.json",source_path,replay_path,review_path,v)
    resolve(root,r["final_snapshot"])
    expected=verify_journal(root,s,r["source"],r,authority=authority)
    if "_orders" in plan:pilot.check_replay(s,r,plan["_orders"][s["trajectory_id"]],CONTRACT["allocation"]["length_bins"])
    items={x["item_id"]:x for x in v["items"]}
    require(len(items)==len(v["items"]) and set(items)==set(expected),"review item coverage")
    rows=[];lineage={}
    for item_id,(kind,record,evidence) in expected.items():
        x=items[item_id]
        require(x["kind"]==kind and x["verdict"]=="accepted","review not accepted")
        criteria={c["id"]:c for c in x["criteria"]}
        require(len(criteria)==len(x["criteria"]) and set(criteria)==set(CONTRACT["required_criteria"]),"review criteria incomplete")
        for cid,c in criteria.items():
            require(c["status"]!="FAIL" and (cid not in CONTRACT["critical_criteria"] or c["status"]=="PASS")
                    and set(c["evidence_locators"])<=set(evidence),"review criterion/evidence failed")
        if "_orders" in plan and kind=="call":
            before,after=record["evidence_locators"]
            require(before in criteria["temporal_causal_order"]["evidence_locators"] and
                    after in criteria["receipt_and_effect_truth"]["evidence_locators"],"missing temporal or effect review evidence")
        prefix=s["trajectory_id"]+"-r"+str(s["revision"])+"-"+item_id
        common=dict(family=s["family"],review="accepted",replay_sha256=v["replay"]["sha256"])
        if kind=="call":
            require(x["gold_label"] is None,"cognition gold label forbidden")
            generated=[dict(common,id=prefix,role="cognition",messages=record["messages"],target=record["target"],commands=list(s["policy"]["commands"]))]
        else:
            role=record["role"];payload=load(resolve(root,record["actual_payload"]))
            label=x["gold_label"]
            if role=="appraisal":
                require(label in appraisal.KOREAN,"unknown appraisal label")
                pair=None
                for symbols,multi in ((tuple("ABCD"),False),(tuple("1234"),False),(tuple("ABCD"),True)):
                    try:
                        pp=[appraisal.messages_for(payload,symbols,reverse)[0] for reverse in (False,True)]
                        for m in pp:adapter.label_plan(m,symbols,allow_multi=multi)
                        pair=pp;break
                    except ValueError:continue
                require(pair is not None,"no appraisal label token plan")
            else:
                require(label in episode.LABELS,"unknown relevance label")
                symbols=episode.SYMBOLS;pair=payload
                require(len(pair)==2,"relevance pair length")
            generated=[]
            for k,m in enumerate(pair):
                choices=json.loads(m[1]["content"])["choices"]
                target=next(key for key,val in choices.items() if val==label)
                generated.append(dict(common,id=prefix+"-"+str(k),role=role,messages=m,target=target,
                                      symbols=list(symbols),gold_label=label,pair_id=prefix))
        for row in generated:
            trainer.encode(adapter,row,4608)
            rows.append(row)
            lineage[row["id"]]={"source":v["source"],"replay":v["replay"],"review":artifact(root,review_path),"item":item_id}
    return splits[s["family"]],rows,lineage


def export_fixture(root,triples,adapter):
    return _export(root,triples,adapter,authority=None)


def stage_production(root,triples,adapter,*,authority):
    require(isinstance(authority,Authority),"trusted authority required")
    return _export(root,triples,adapter,authority=authority)


def _export(root,triples,adapter,*,authority):
    root=root.resolve()
    triples=sorted(triples,key=lambda t:(load(t[0])["trajectory_id"],load(t[0])["revision"]))
    with locked(root):
        plan,_,_=check_plan(root,authority,include_orders=True)
        check_adapter(plan,adapter)
        is_fixture=plan["dataset_id"].startswith("fixture-")
        require(is_fixture==(authority is None),"fixture and production stage cannot be interchanged")
        dest=root/("export" if is_fixture else "candidate")
        identity={"plan":artifact(root,root/"plan.json"),"inputs":[[artifact(root,p) for p in t] for t in triples],
                  "pipeline":durable.digest(Path(__file__)),"contract":durable.digest(CONTRACT_PATH),
                  "trust_policy":None if is_fixture else authority.policy_hash,
                  "dictionary_sha256":ARCHIVE_SHA256 if any(load(t[0])["dictionary_refs"] for t in triples) else None,
                  "source_signatures":[] if is_fixture else [artifact(root,t[0].with_suffix(".signature.json")) for t in triples],
                  "review_signatures":[] if is_fixture else [artifact(root,t[2].with_suffix(".signature.json")) for t in triples],
                  "trainer_sha256":durable.digest(Path(trainer.__file__)),
                  "approval_sha256":durable.digest(Path(__file__).with_name("aram_v2_approval.py")),
                  "dictionary_module_sha256":durable.digest(Path(__file__).with_name("aram_v2_dictionary.py")),
                  "plan_signature":None if is_fixture else artifact(root,root/"approvals"/"plan.json")}
        identity["pilot_sha256"]=durable.digest(Path(pilot.__file__))
        if dest.exists():
            require(durable.sealed_files_valid(dest) and load(dest/"identity.json")==identity,"published export invalid or inputs changed")
            return dest
        for p in root.glob(".export-pending-*"):quarantine(p,root)
        stage=root/(".export-pending-"+uuid.uuid4().hex);stage.mkdir()
        buffers={s:[] for s in ("train","validation","sealed")}
        collections={};fixture_families={};trajectory_ids=set()
        fixture_hashes={f["id"]:f["artifact"]["sha256"] for f in plan["fixtures"]}
        manifest=dict(schema=trainer.SCHEMA,runtime_files=trainer.fingerprint(),review_status="approved",
                      replay_status="pass",splits={s:[] for s in buffers},experiment1_training_authorized=False)
        counts=Counter();coverage=Counter()
        shard_limit=CONTRACT["allocation"]["shard_target_rows"]
        def flush(split):
            batch=buffers[split]
            if not batch:return
            p=stage/f"{split}-{len(manifest['splits'][split]):04}.jsonl"
            with p.open("w",encoding="utf-8") as f:
                for row in batch:f.write(json.dumps(row,ensure_ascii=False)+"\n")
            manifest["splits"][split].append(dict(path=p.name,sha256=durable.digest(p),rows=len(batch)))
            batch.clear()
        analysis={}
        index_path=stage/"prompt-index.sqlite"
        with closing(sqlite3.connect(index_path)) as index, (stage/"lineage.jsonl").open("w",encoding="utf-8") as links_out:
            index.execute("CREATE TABLE prompts (digest TEXT PRIMARY KEY, split TEXT NOT NULL) WITHOUT ROWID")
            for triple in triples:
                s=load(triple[0])
                require(s["trajectory_id"] not in trajectory_ids,"multiple revisions of same trajectory in export")
                trajectory_ids.add(s["trajectory_id"])
                require(collections.setdefault(s["collection"],s["family"])==s["family"],"collection crosses families")
                for f in s["fixture_refs"]:
                    require(f in fixture_hashes and fixture_families.setdefault(fixture_hashes[f],s["family"])==s["family"],"shared fixture crosses families")
                split,rows,links=review_rows(root,*triple,adapter,authority=authority)
                coverage.update(s["coverage_ids"])
                if "_orders" in plan:pilot.count_trajectory(analysis,split,plan["_orders"][s["trajectory_id"]],s,load(triple[1]),rows)
                for row in sorted(rows,key=lambda row:row["id"]):
                    digest=appraisal.experience.digest(row["messages"])
                    index.execute("INSERT OR IGNORE INTO prompts VALUES (?,?)",(digest,split))
                    require(index.execute("SELECT split FROM prompts WHERE digest=?",(digest,)).fetchone()[0]==split,
                            "identical model input crosses splits")
                    links_out.write(json.dumps({"id":row["id"],**links[row["id"]]},ensure_ascii=False)+"\n")
                    buffers[split].append(row);counts[split]+=1
                    if len(buffers[split])>=shard_limit:flush(split)
        index_path.unlink()
        if "_orders" in plan:require(trajectory_ids==set(plan["_orders"]),"incomplete assigned batch")
        for split in buffers:flush(split)
        report=trainer.inspect_export(stage,manifest,adapter,4608)
        # Never publish a trainer-admissible manifest for diagnostic fixtures.
        manifest["review_status"]="fixture_only" if is_fixture else "pending_release"
        manifest["fixture_only"]=is_fixture
        write(stage/"manifest.json",manifest);write(stage/"identity.json",identity)
        write(stage/"preflight.json",report)
        if "_orders" in plan:
            allocation=load(resolve(root,plan["allocation_review"]))
            if allocation["stage"]=="first-pilot":
                for split, counts in analysis.items():
                    for role,labels in (("appraisal",appraisal.KOREAN),("relevance",episode.LABELS)):
                        require(all(counts["gold_opportunities"][role+"/"+v] for v in labels),"missing pilot label in "+split)
            write(stage/"pilot-analysis.json",{"stage":allocation["stage"],"by_split":analysis,
                  "tokenizer_exposure":report,"semantic_status":"requires independent audit"})
        write(stage/"coverage.json",{"fixture_only":is_fixture,"accepted_rows":sum(counts.values()),
                                    "declared_ids":dict(coverage),
                                    "semantic_coverage":"NOT RUN"})
        write(stage/"dedup.json",{"exact_consumer_check":"PASS","semantic_review":"NOT RUN"})
        publish(stage,dest)
        return dest

AUDIT_CRITERIA=("coverage","semantic_dedup","source_rights_privacy","safety","semantic_quality","sealed_split_integrity")

def release_production(root,adapter,*,authority):
    """Publish independently approved data, NEVER authorize a training execution."""
    root=Path(root).resolve()
    with locked(root):
        plan,_,_=check_plan(root,authority,include_orders=True)
        require(not plan["dataset_id"].startswith("fixture-") and isinstance(authority,Authority),"fixture cannot be released")
        check_adapter(plan,adapter)
        candidate=root/"candidate"
        require(durable.sealed_files_valid(candidate),"candidate seal mismatch")
        identity=load(candidate/"identity.json")
        require(identity["plan"]==artifact(root,root/"plan.json") and identity["trust_policy"]==authority.policy_hash
                and identity["pipeline"]==durable.digest(Path(__file__)) and identity["contract"]==durable.digest(CONTRACT_PATH)
                and identity.get("pilot_sha256")==durable.digest(Path(pilot.__file__))
                and identity["trainer_sha256"]==durable.digest(Path(trainer.__file__))
                and identity["approval_sha256"]==durable.digest(Path(__file__).with_name("aram_v2_approval.py"))
                and identity["dictionary_module_sha256"]==durable.digest(Path(__file__).with_name("aram_v2_dictionary.py")),
                "candidate identity mismatch")
        resolve(root,identity["plan_signature"])
        require(len(identity["inputs"])==len(identity["source_signatures"])==len(identity["review_signatures"]),
                "candidate signature coverage")
        for refs,source_sig,review_sig in zip(identity["inputs"],identity["source_signatures"],identity["review_signatures"]):
            sp,rp,vp=[resolve(root,x) for x in refs]
            require(resolve(root,source_sig)==sp.with_suffix(".signature.json")
                    and resolve(root,review_sig)==vp.with_suffix(".signature.json"),"candidate signature identity")
            # Recheck current authority and complete journal, not just candidate self-reported status.
            review_rows(root,sp,rp,vp,adapter,authority=authority)
        manifest=load(candidate/"manifest.json")
        require(manifest["review_status"]=="pending_release" and manifest["fixture_only"] is False
                and manifest["experiment1_training_authorized"] is False,"candidate not releasable")
        audit_path=root/"approvals"/"dataset-audit.json"
        audit=load(audit_path)
        require(set(audit)=={"criteria","decision"} and audit["decision"]=="PASS"
                and set(audit["criteria"])==set(AUDIT_CRITERIA),"dataset audit incomplete")
        for criterion in audit["criteria"].values():
            require(set(criterion)=={"status","evidence"} and criterion["status"]=="PASS" and criterion["evidence"],
                    "dataset audit criterion failed")
            for evidence in criterion["evidence"]:resolve(root,evidence)
        binding={"policy_sha256":authority.policy_hash,"plan_sha256":identity["plan"]["sha256"],
                 "candidate_seal_sha256":durable.digest(candidate/durable.SEAL),
                 "manifest_sha256":durable.digest(candidate/"manifest.json"),"audit_sha256":durable.digest(audit_path),
                 "training_authorized":False}
        auditor=authority.audit(root/"approvals"/"dataset-audit.signature.json",binding)
        owner=authority.release(root/"approvals"/"dataset-release.signature.json",
                                dict(binding,auditor=auditor,audit_signature_sha256=durable.digest(root/"approvals"/"dataset-audit.signature.json")))
        manifest["review_status"]="approved"
        # Re-run the exact trainer preflight before publication. Release never sets training permission.
        require(trainer.inspect_export(candidate,manifest,adapter,4608)==load(candidate/"preflight.json"),
                "candidate preflight mismatch")
        dest=root/"released"
        receipt=dict(binding,auditor=auditor,owner=owner,training_authorized=False,
                     owner_signature_sha256=durable.digest(root/"approvals"/"dataset-release.signature.json"))
        if dest.exists():
            require(durable.sealed_files_valid(dest) and load(dest/"release.json")==receipt,"existing release mismatch")
            return dest
        for p in root.glob(".release-pending-*"):quarantine(p,root)
        stage=root/(".release-pending-"+uuid.uuid4().hex)
        shutil.copytree(candidate,stage,ignore=shutil.ignore_patterns(durable.SEAL))
        write(stage/"manifest.json",manifest)
        write(stage/"release.json",receipt)
        publish(stage,dest)
        return dest
