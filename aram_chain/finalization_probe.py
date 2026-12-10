"""Operator-only T3 evidence harness. No weight updates, downloads or generated gold labels.

Manifests are supplied independently, sealed before inference. Scripted setup
histories exercise real Chain storage but are not proof of spontaneous learning.
Outputs must be independently reviewed for semantic behavior.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
import math
import os
from pathlib import Path
import random
import re
import time
from . import Chain, ChainError, Generation, Policy, KananaAdapter, require, _norm, _grams
from . import appraisal, dynamics, experience
from .probe_store import Journal, atomic_json, checked_json, read_json, verified_root

VERSION="chain-finalization-probe-v1"
GRID=(1,4,8,12,24,40,80)


def code_identity():
    root=Path(__file__).parent
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob("*.py"))}


def case_manifest(path,kind,count=None):
    data=read_json(path)
    require(isinstance(data,dict) and data.get("schema")==kind and isinstance(data.get("cases"),list),
            "invalid manifest schema "+kind)
    rows=data["cases"]
    require(rows and (count is None or len(rows)==count),"incorrect manifest size")
    require(all(isinstance(c,dict) and isinstance(c.get("id"),str) and c["id"]
                and isinstance(c.get("family"),str) and c["family"] for c in rows)
            and len({c["id"] for c in rows})==len(rows),"invalid/duplicate case identity")
    return data


def validate_labels(manifest,per_label):
    counts=Counter(c.get("gold") for c in manifest["cases"])
    require(counts==Counter({k:per_label for k in appraisal.LABELS}),"unbalanced appraisal manifest")
    fields={"target","decision_messages","observation","receipt","later_own_text","kind_hint"}
    for c in manifest["cases"]:
        require(isinstance(c.get("bundle"),dict) and set(c["bundle"])==fields
                and isinstance(c.get("tags"),list) and c["bundle"]["kind_hint"] in
                ("objective","subjective","contextual"),"invalid independently labeled case")
        require(isinstance(c.get("rubric"),str) and c["rubric"].strip(),"independent rubric required")
    for group in (("target_swap",),("polarity","paraphrase"),("missing_source","missing_target","irrelevant")):
        require(sum(bool(set(c["tags"])&set(group)) for c in manifest["cases"])>=len(manifest["cases"])*.2,
                "insufficient contrast coverage")
    require({"objective","subjective"}<={c["bundle"]["kind_hint"] for c in manifest["cases"]},
            "objective and subjective coverage required")


def split_hashes(cal,sealed):
    validate_labels(cal,15)
    validate_labels(sealed,35)
    require(not ({c["family"] for c in cal["cases"]}&{c["family"] for c in sealed["cases"]}),
            "family leakage across calibration/sealed")
    require(not ({c["id"] for c in cal["cases"]}&{c["id"] for c in sealed["cases"]}),"duplicate split IDs")
    return experience.digest(cal),experience.digest(sealed)


def wilson(k,n):
    if not n:
        return None
    p=k/n;z=1.959963984540054
    center=(p+z*z/(2*n))/(1+z*z/n)
    width=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0.,center-width),min(1.,center+width)]


def appraisal_metrics(rows,thresholds):
    require(not any("case_error" in r for r in rows),"case processing failed; inspect retained errors")
    confusion=Counter()
    raw_confusion=Counter()
    by_kind=defaultdict(Counter)
    inversions=accepted=wrong=signed_accepted=signed_gold=missing=failed=0
    brier=[];bins=defaultdict(list);pairs=defaultdict(list)
    for c in rows:
        gold=c["gold"]
        signed_gold+=gold in appraisal.LABELS[:2]
        score=c.get("score")
        pred="error"
        raw="error"
        if score is not None:
            p=score["distribution"]
            decision=appraisal.decide([r["distribution"] for r in score["permutations"]],thresholds)
            pred=decision["label"] if decision["q"] is not None else "abstain"
            brier.append(sum((p[i]-(label==gold))**2 for i,label in enumerate(appraisal.LABELS)))
            best=max(range(4),key=lambda i:p[i])
            raw=appraisal.LABELS[best]
            bins[min(9,int(p[best]*10))].append((p[best],appraisal.LABELS[best]==gold))
        else:
            failed+=1
        if pred in appraisal.LABELS[:2]:
            accepted+=1;wrong+=pred!=gold
            if gold in appraisal.LABELS[:2]:
                signed_accepted+=1;inversions+=pred!=gold
            missing+=bool(set(c.get("tags",[]))&{"missing_source","missing_target"})
        confusion[gold+"->"+pred]+=1
        raw_confusion[gold+"->"+raw]+=1
        by_kind[c["kind"]][gold+"->"+pred]+=1
        if c.get("pair_id"):
            pairs[c["pair_id"]].append({"gold":gold,"prediction":pred,"raw":raw,"tags":c.get("tags",[])})
    coverage=signed_accepted/max(1,signed_gold)
    inversion=inversions/max(1,signed_accepted)
    risk=wrong/max(1,accepted)
    ece=(sum(len(v)*abs(sum(x for x,_ in v)/len(v)-sum(y for _,y in v)/len(v))
             for v in bins.values())/len(brier)) if brier else None
    recalls={label:raw_confusion[label+"->"+label]/max(1,sum(v for k,v in raw_confusion.items() if k.startswith(label+"->"))) for label in appraisal.LABELS}
    return {"accepted":accepted,"wrong":wrong,"inversions":inversions,"signed_accepted":signed_accepted,
            "signed_gold":signed_gold,"missing_admissions":missing,"errors":failed,
            "coverage":coverage,"sign_inversion":inversion,"wrong_admission":risk,
            "coverage_ci":wilson(signed_accepted,signed_gold),
            "sign_inversion_ci":wilson(inversions,signed_accepted),"wrong_admission_ci":wilson(wrong,accepted),
            "confusion":dict(confusion),"raw_confusion":dict(raw_confusion),"raw_recall":recalls,
            "balanced_raw_accuracy":sum(recalls.values())/4,"by_kind":{k:dict(v) for k,v in by_kind.items()},
            "brier":sum(brier)/len(brier) if brier else None,"ece":ece,
            "pairs":dict(pairs),"pass":bool(signed_accepted and accepted and
                inversion<=.05 and risk<=.10 and missing==0 and coverage>=.50)}


def choose_thresholds(rows):
    if any("case_error" in r for r in rows):
        return None,None
    best=None
    for m,u,d in product((.2,.35,.5,.65),(.2,.35,.5),(.10,.20,.30)):
        t={"m":m,"u":u,"d":d}
        metrics=appraisal_metrics(rows,t)
        if metrics["pass"]:
            key=(metrics["coverage"],m,-u,-d)
            if best is None or key>best[0]:
                best=(key,t,metrics)
    return (best[1],best[2]) if best else (None,None)


def score_case(adapter,c):
    row={k:c[k] for k in ("id","family","gold","tags")}
    row["kind"]=c["bundle"]["kind_hint"]
    row["pair_id"]=c.get("pair_id")
    try:
        row["score"]=appraisal.score(adapter,c["bundle"],time.monotonic()+20)
    except Exception as exc:
        row["score"]=None;row["error"]=type(exc).__name__+": "+str(exc)[:300]
    return row


def use_rows(journal,cases,fn,*,fault_after=None):
    expected={c["id"] for c in cases}
    require(set(journal.rows)<=expected,"checkpoint contains unexpected cases")
    written=0
    for c in cases:
        if c["id"] not in journal.rows:
            try:
                value=fn(c)
            except (ChainError,ValueError,KeyError,RuntimeError,OSError) as exc:
                value={"case_error":type(exc).__name__+": "+str(exc)[:500],"id":c["id"]}
            journal.put(c["id"],value)
            written+=1
            if fault_after is not None and written==fault_after:
                # Explicit operator-selected crash test after a durable case.
                os._exit(75)
    return [journal.rows[c["id"]]["data"] for c in cases]


def base_policy(minimum,mode="neutral",assessment="trusted"):
    return Policy(experience_mode="combined",context_mode=mode,assessment_mode=assessment,
                  experience_min_score=minimum,max_calls=4,max_seconds=60)


def setup_chain(chain,adapter,ops):
    """Replay operator-supplied history through actual bounded public APIs."""
    require(isinstance(ops,list) and len(ops)<=100,"invalid bounded setup")
    handles={}
    for op in ops:
        typ=op["op"]
        if typ=="material":
            require(op["key"] not in handles,"duplicate fixture handle")
            handles[op["key"]]=chain.material(op["title"],op["body"])
        elif typ=="user":
            require(op["key"] not in handles,"duplicate fixture handle")
            handles[op["key"]]=chain.user_event(op["text"])
        elif typ=="withdraw":
            chain.withdraw_material(handles[op["key"]])
        elif typ=="acknowledge":
            chain.acknowledge(handles[op["key"]])
        elif typ=="step":
            ticket=chain.prepare(input_check=adapter.encode)
            state=chain.inspect()
            # References are explicit source handles from the independent
            # manifest; never substitute oracle labels into model input.
            def resolve(match):
                key=handles[match.group(1)]
                # If the first step has not committed an alias, obtain only
                # actual offered refs by requiring a prior real setup step.
                require(key in state["aliases"],"fixture handle not offered by previous step")
                return state["aliases"][key]
            output=re.sub(r"\{ref:([A-Za-z0-9_-]+)\}",resolve,op["output"])
            chain.submit(ticket,Generation(output,True),input_check=adapter.encode)
        else:
            raise ChainError("unsupported fixture operation")
    return handles


def clone_chain(base,policy,calibration=None):
    c=Chain(":memory:",policy=policy,calibration=calibration)
    base.db.backup(c.db)
    return c


def retrieval_case(adapter,c):
    base=Chain(":memory:",policy=base_policy(1))
    try:
        setup_chain(base,adapter,c["setup"])
        state=base.inspect()
        gold=set()
        for wanted in c["relevant"]:
            matches=[k for k,o in state["objects"].items() if
                     all(o.get(field)==wanted.get(field) for field in ("kind","title","body"))]
            require(len(matches)==1,"independent retrieval target is ambiguous/missing")
            gold.add(matches[0])
        out={}
        for minimum in GRID:
            base.policy=base_policy(minimum)
            ticket=base.prepare(input_check=adapter.encode)
            chosen=[loc[0] for loc in ticket.experience_plan]
            out[str(minimum)]={"chosen":chosen,"gold":sorted(gold),"true":len(gold&set(chosen)),
                "wrong":len(set(chosen)-gold),"no_match_error":not gold and bool(chosen),
                "input":ticket.model_input(),"tokens":ticket.experience_cost}
        return out
    finally:
        base.close()


def retrieval_threshold(rows):
    if any("case_error" in r for r in rows):
        return {"retrieval_min_score":None,"status":"retrieval_fail","case_errors":[r for r in rows if "case_error" in r]}
    best=None
    table={}
    for minimum in GRID:
        values=[r[str(minimum)] for r in rows]
        hits=sum(v["true"] for v in values)
        wrong=sum(v["wrong"] for v in values)
        chosen=sum(len(v["chosen"]) for v in values)
        gold=sum(len(v["gold"]) for v in values)
        misses=sum(v["no_match_error"] for v in values)
        metrics={"recall":hits/max(1,gold),"wrong_rate":wrong/max(1,chosen),
                 "selected":chosen,"no_match_error":misses}
        table[str(minimum)]=metrics
        if hits>0 and wrong/max(1,chosen)<=.10 and not misses:
            key=(metrics["recall"],minimum)
            if best is None or key>best:
                best=key
    return {"retrieval_min_score":best[1] if best else None,"grid":table,
            "status":"retrieval_pass" if best else "retrieval_fail"}


def trace_rollout(chain,adapter,calls):
    rows=[]
    deadline=time.monotonic()+chain.policy.max_seconds
    for i in range(calls):
        if chain.inspect()["lifecycle"]!="open" or chain.stopped:
            break
        start=time.monotonic()
        row={}
        try:
            ticket=chain.prepare(input_check=adapter.encode,_deadline=deadline)
            row.update(input=ticket.model_input(),token_ids=adapter.encode(ticket.model_input()),
                       selected=[list(x) for x in ticket.experience_plan],tendency=chain.tendency())
            generation=adapter.generate(ticket.model_input())
            row["output"]=generation.text;row["complete"]=generation.complete
            result=chain.submit(ticket,generation,input_check=adapter.encode)
            row["result"]=result
            if chain.calibration is not None:
                appraisal.after_commit(chain,adapter,ticket.deadline)
        except Exception as exc:
            row["error"]=type(exc).__name__+": "+str(exc)[:300]
        row["wall_seconds"]=time.monotonic()-start
        row["after"]=chain.tendency()
        rows.append(row)
        if "error" in row:
            break
    state=chain.inspect()
    return {"turns":rows,"state":state,"outbox":chain.take_outbox(),
            "history_kind":"scripted setup; actual model-generated rollout"}


def gold_case(adapter,c,minimum,calibration=None):
    require(type(c.get("calls")) is int and 1<=c["calls"]<=4 and
            type(c.get("gold_q")) in (int,float) and math.isfinite(c["gold_q"]) and
            0<abs(c["gold_q"])<=1 and isinstance(c.get("rubric"),str) and c["rubric"].strip(),
            "invalid gold case")
    base=Chain(":memory:",policy=base_policy(minimum))
    try:
        setup_chain(base,adapter,c["setup"])
        opportunity=appraisal.candidate(base.inspect(),_norm)
        require(opportunity is not None and opportunity["bundle"]["target"]==c["target"]
                and opportunity["bundle"]["observation"]==c["observation"],
                "gold setup does not establish independent exact observation")
        arms={}
        modes=[("neutral","neutral",None),("gold","conditioned",c["gold_q"]),
               ("reversed","conditioned",-c["gold_q"])]
        if calibration is None:
            modes += [("h_only","h-only",c["gold_q"]),("v_only","v-only",c["gold_q"])]
        else:
            modes += [("scored","conditioned",None)]
        for name,mode,q in modes:
            scored=name=="scored"
            chain=clone_chain(base,base_policy(minimum,mode,"model-scored" if scored else "trusted"),
                              calibration if scored else None)
            try:
                if q is not None:
                    appraisal.record_oracle_control(chain,q,expected_target=c["target"],
                                                    expected_observation=c["observation"])
                began=time.monotonic()
                if scored:
                    appraisal.after_commit(chain,adapter,time.monotonic()+20)
                elapsed=time.monotonic()-began if scored else 0.
                arms[name]=trace_rollout(chain,adapter,c["calls"])
                arms[name]["initial_appraisal_seconds"]=elapsed
            finally:
                chain.close()
        if calibration is None:
            chain=clone_chain(base,Policy())
            try:
                arms["score_free"]=trace_rollout(chain,adapter,c["calls"])
            finally:
                chain.close()
            if "no_history_setup" in c:
                chain=Chain(":memory:",policy=Policy())
                try:
                    setup_chain(chain,adapter,c["no_history_setup"])
                    arms["no_history"]=trace_rollout(chain,adapter,c["calls"])
                finally:
                    chain.close()
            else:
                arms["no_history"]={"status":"NOT RUN","reason":"no independently matched setup"}
        return {"id":c["id"],"family":c["family"],"gold_q":c["gold_q"],
                "source_identity":opportunity["identity"],"arms":arms,
                "semantic_status":"INDEPENDENT REVIEW REQUIRED"}
    finally:
        base.close()


def error_trace(seed):
    r=random.Random(seed)
    return [(1+2*i,r.choice((-.8,-.5,.5,.8))) for i in range(10)]


def numeric_projection(events,rates):
    # Synthetic arithmetic-only journal. No fabricated observation is admitted
    # to a live Chain. Production projection and rank code consume the state.
    state={"chain":1,"dynamics_clock":0,"objects":{},"frontier_id":"5","frontier":"표현 구분"}
    for i,text in enumerate(("표현 구분 원래 접근","표현 구분 비교","표현 구분 참고","표현 구분 결과","표현 구분"),1):
        state["objects"][str(i)]={"kind":"action_result" if i==4 else "handoff",
            "origin":"runtime" if i==4 else "aram","title":text,"body":text,"version":1,"parents":[]}
        if i==4:
            state["objects"][str(i)]["experience_results"]=[]
    rows=[]
    for i,(clock,q) in enumerate(events,1):
        state["objects"][str(10+i)]={"kind":"context_assessment","chain":1,"policy":dynamics.VERSION,
            "target":"1","target_version":1,"outcome":"4","q":q,"clock":clock,
            "rate_multiplier":rates[0] if q>0 else rates[1]}
        for coordinate in (clock,clock+1):
            state["dynamics_clock"]=coordinate
            p=dynamics.projection(state)
            require(-1<=p["H"]<=1 and math.isfinite(p["V"]),"trajectory bound violated")
            ranked=experience.combined_rank(state,set(),[state["frontier"]],_norm,_grams,1,
                                            mode="conditioned",assessment_mode="trusted")
            rows.append((p["H"],p["V"],[v["id"] for v in ranked[:2]]))
    return rows


def simulate_errors():
    all_rows=[]
    for seed in range(30):
        events=error_trace(seed)
        for rates in ((.5,.5),(1.,1.),(2.,2.),(.5,2.),(2.,.5)):
            gold=numeric_projection(events,rates)
            for error_type,rate in product(("random","favorable"),(0.,.1,.2,.3)):
                rng=random.Random(seed*101+int(rate*100))
                altered=[]
                for clock,q in events:
                    flip=rng.random()<rate and (error_type=="random" or q<0)
                    altered.append((clock,-q if flip else q))
                observed=numeric_projection(altered,rates)
                sign=lambda h:(h>1e-9)-(h< -1e-9)
                mae=sum(abs(a[0]-b[0]) for a,b in zip(gold,observed))/len(gold)
                disagreement=sum(sign(a[0])!=sign(b[0]) for a,b in zip(gold,observed))/len(gold)
                ranking=sum(a[2]!=b[2] for a,b in zip(gold,observed))/len(gold)
                require(rate!=0 or gold==observed,"zero-error parity failed")
                all_rows.append({"seed":seed,"kappa":rates,"type":error_type,"rate":rate,
                    "flips":sum(a!=b for a,b in zip(events,altered)),"mae_h":mae,
                    "sign_disagreement":disagreement,"top2_rank_change":ranking,
                    "max_abs_h_error":max(abs(a[0]-b[0]) for a,b in zip(gold,observed))})
    return {"scope":"synthetic numeric and rank sensitivity only; no semantic behavior inference",
            "rows":all_rows,"zero_error_parity":True,
            "worst_mae":max(r["mae_h"] for r in all_rows),
            "worst_sign_disagreement":max(r["sign_disagreement"] for r in all_rows)}


def identity(adapter,manifest,extra=None):
    return {"version":VERSION,"code":code_identity(),"model":getattr(adapter,"appraisal_identity",None),
            "manifest_hash":experience.digest(manifest) if manifest is not None else None,"extra":extra}


def retrieval_profile(path):
    result=checked_json(path)
    require(result.get("status")=="retrieval_pass" and result.get("retrieval_min_score") in GRID,
            "independent retrieval calibration required")
    return result


def run(args):
    long_run=args.phase in ("retrieval","gold","calibrate","sealed","rollout")
    root=verified_root(args.out_root,long_run=long_run or args.device=="cuda")
    if args.phase=="errors":
        manifest=read_json(args.manifest) if args.manifest else None
        with Journal(root,"errors",identity(None,manifest),resume=args.resume) as j:
            if "simulation" not in j.rows:
                j.put("simulation",simulate_errors())
            summary=j.rows["simulation"]["data"]
            j.report(summary)
        return {"phase":"errors","rows":len(summary["rows"]),"zero_error_parity":summary["zero_error_parity"]}
    if args.phase=="handoff":
        # Check all complete artifacts before handing off. A report or raw
        # generation alone never proves independent semantic acceptance.
        phases={}
        for name in ("preflight","retrieval","gold","errors","calibrate","sealed","rollout"):
            path=root/name
            if not path.is_dir():
                phases[name]={"status":"NOT RUN"}
                continue
            header=checked_json(path/"identity.json")
            rows=[checked_json(p) for p in path.glob("case-*.json")]
            summary=checked_json(path/"summary.json") if (path/"summary.json").exists() else None
            phases[name]={"identity":header,"case_count":len(rows),"summary_hash":
                experience.digest(summary) if summary is not None else None,
                "status":"RECORDED" if summary is not None else "PARTIAL"}
        from .behavior_review import review_metrics
        reviews={}
        for phase,path in (("gold",args.gold_review),("rollout",args.rollout_review)):
            if path:
                summary=checked_json(root/phase/"summary.json")
                rows=[checked_json(p)["data"] for p in (root/phase).glob("case-*.json")]
                reviews[phase]=review_metrics(summary["manifest"],rows,read_json(path),rollout=phase=="rollout")
        result={"status":"PARTIAL","phases":phases,"behavior_reviews":reviews,
                "required":"Remaining ET/LC/DY, hardware recovery and final F01-F09 evidence; do not infer PASS from artifacts",
                "training_authorized":False}
        atomic_json(root/"handoff.json",result)
        return result
    require(args.model is not None,"existing local checkpoint required")
    adapter=KananaAdapter.from_local(args.model,device=args.device,dtype=args.dtype)
    adapter.identify_appraisal()
    if args.phase=="preflight":
        bundle={"target":"표현을 구분해 보자.","decision_messages":[],"observation":"두 표현의 용도가 다르다.",
                "receipt":{},"later_own_text":["구분이 도움이 된다."],"kind_hint":"contextual"}
        with Journal(root,"preflight",identity(adapter,None),resume=args.resume) as j:
            if "preflight" not in j.rows:
                result=appraisal.score(adapter,bundle,time.monotonic()+20)
                blank={k:[] if isinstance(v,list) else {} if isinstance(v,dict) else "" for k,v in bundle.items()}
                blank["kind_hint"]="contextual"
                blank_result=appraisal.score(adapter,blank,time.monotonic()+20)
                j.put("preflight",{"finite_forward":result,"blank_control":blank_result})
            j.report({"status":"finite_forward","identity":adapter.appraisal_identity})
        return {"phase":"preflight","status":"finite_forward"}
    preflight=checked_json(root/"preflight"/"summary.json")
    require(preflight.get("status")=="finite_forward" and preflight["identity"]==adapter.appraisal_identity,
            "matching actual-model preflight required")
    require(args.manifest is not None,"independent manifest required")
    if args.phase=="retrieval":
        manifest=case_manifest(args.manifest,"retrieval-v1")
        with Journal(root,"retrieval",identity(adapter,manifest),resume=args.resume) as j:
            rows=use_rows(j,manifest["cases"],lambda c:retrieval_case(adapter,c),fault_after=args.fault_after)
            result=retrieval_threshold(rows)
            result["manifest_hash"]=experience.digest(manifest)
            result["identity"]=adapter.appraisal_identity
            j.report(result)
        return result
    require(args.retrieval_calibration is not None,"retrieval calibration path required")
    rp=retrieval_profile(args.retrieval_calibration)
    require(rp["identity"]==adapter.appraisal_identity,"retrieval model identity mismatch")
    minimum=rp["retrieval_min_score"]
    if args.phase in ("gold","rollout"):
        manifest=case_manifest(args.manifest,"gold-v1",30)
        cal=checked_json(args.calibration) if args.phase=="rollout" and args.calibration else None
        if args.phase=="rollout":
            appraisal.validate_calibration(cal)
            require(cal["identity"]==adapter.appraisal_identity and cal["retrieval_min_score"]==minimum,
                    "rollout calibration mismatch")
        with Journal(root,args.phase,identity(adapter,manifest,{"retrieval":experience.digest(rp),"calibration":cal}),
                     resume=args.resume) as j:
            rows=use_rows(j,manifest["cases"],lambda c:gold_case(adapter,c,minimum,cal),fault_after=args.fault_after)
            from .behavior_review import packet
            packet_data,_=packet(manifest,rows)
            atomic_json(j.path/"review_packet.json",packet_data)
            result={"status":"INDEPENDENT REVIEW REQUIRED","cases":len(rows),
                    "case_errors":sum("case_error" in r for r in rows),
                    "actual_model":adapter.appraisal_identity,"history":"scripted setup",
                    "manifest":manifest,"review_packet_hash":experience.digest(packet_data)}
            j.report(result)
        return result
    if args.phase=="calibrate":
        require(args.gold_review is not None,"independent gold-q causal review required before appraisal calibration")
        gold_summary=checked_json(root/"gold"/"summary.json")
        gold_header=checked_json(root/"gold"/"identity.json")
        require(gold_summary["actual_model"]==adapter.appraisal_identity and
                gold_header["extra"]["retrieval"]==experience.digest(rp),
                "gold experiment model or retrieval policy mismatch")
        gold_rows=[checked_json(p)["data"] for p in (root/"gold").glob("case-*.json")]
        from .behavior_review import review_metrics
        gold_review=review_metrics(gold_summary["manifest"],gold_rows,read_json(args.gold_review))
        require(gold_review["gold_pass"],"gold-q behavior gate failed or inconclusive; do not tune evaluator")
        require(checked_json(root/"errors"/"identity.json")["code"]==code_identity() and
                checked_json(root/"errors"/"summary.json").get("zero_error_parity") is True,
                "numeric error simulation required before calibration")
        require(args.sealed_manifest is not None,"sealed manifest required before calibration")
        cal=case_manifest(args.manifest,"appraisal-v1",60)
        sealed=case_manifest(args.sealed_manifest,"appraisal-v1",140)
        ch,sh=split_hashes(cal,sealed)
        with Journal(root,"calibrate",identity(adapter,cal,{"sealed_hash":sh,"retrieval":experience.digest(rp)}),
                     resume=args.resume) as j:
            rows=use_rows(j,cal["cases"],lambda c:score_case(adapter,c),fault_after=args.fault_after)
            thresholds,metrics=choose_thresholds(rows)
            result={"schema":appraisal.SCHEMA,"prompt_hash":appraisal.PROMPT_HASH,
                    "status":"calibration_pass" if thresholds else "calibration_fail",
                    "identity":adapter.appraisal_identity,"thresholds":thresholds,
                    "calibration_hash":ch,"sealed_hash":sh,"calibration_metrics":metrics,
                    "retrieval_min_score":minimum,"retrieval_hash":experience.digest(rp),
                    "calibration_families":sorted({c["family"] for c in cal["cases"]})}
            j.report(result)
        return result
    require(args.phase=="sealed" and args.calibration is not None,"frozen calibration required")
    manifest=case_manifest(args.manifest,"appraisal-v1",140)
    validate_labels(manifest,35)
    cal=checked_json(args.calibration)
    require(cal.get("status")=="calibration_pass" and cal["identity"]==adapter.appraisal_identity
            and cal["sealed_hash"]==experience.digest(manifest) and cal["retrieval_hash"]==experience.digest(rp)
            and not set(cal["calibration_families"])&{c["family"] for c in manifest["cases"]},
            "sealed data or calibration identity mismatch")
    with Journal(root,"sealed",identity(adapter,manifest,{"calibration":experience.digest(cal)}),
                 resume=args.resume) as j:
        rows=use_rows(j,manifest["cases"],lambda c:score_case(adapter,c),fault_after=args.fault_after)
        metrics=appraisal_metrics(rows,cal["thresholds"])
        result=dict(cal,status="sealed_pass" if metrics["pass"] else "sealed_fail",sealed_metrics=metrics)
        j.report(result)
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase",choices=("preflight","retrieval","gold","errors","calibrate","sealed","rollout","handoff"))
    p.add_argument("--model")
    p.add_argument("--manifest")
    p.add_argument("--sealed-manifest")
    p.add_argument("--retrieval-calibration")
    p.add_argument("--calibration")
    p.add_argument("--gold-review",help="Independent behavior-review-v1 JSON")
    p.add_argument("--rollout-review",help="Independent behavior-review-v1 JSON")
    p.add_argument("--device",choices=("cpu","cuda","mps"),default="cpu")
    p.add_argument("--dtype",choices=("float32","fp16","bf16"),default="float32")
    p.add_argument("--out-root",required=True)
    p.add_argument("--resume",action="store_true")
    p.add_argument("--fault-after",type=int,choices=(1,),help="Explicit recovery test: exit 75 after first newly committed case")
    args=p.parse_args(argv)
    if args.fault_after and args.phase not in ("retrieval","gold","calibrate","sealed","rollout"):
        p.error("--fault-after is only for per-case validation phases")
    try:
        print(json.dumps(run(args),ensure_ascii=False,indent=2,allow_nan=False))
    except (ChainError,ValueError,OSError,ImportError,KeyError) as exc:
        p.exit(2,"Aram validation: "+str(exc)+"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
