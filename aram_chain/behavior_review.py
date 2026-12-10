"""Independent behavior review packet and paired family-cluster statistics."""
from collections import defaultdict
import math
import random
from . import require, experience


def packet(manifest,rows):
    entries=[]
    cases={c["id"]:c for c in manifest["cases"]}
    mapping={}
    order={c["id"]:i for i,c in enumerate(manifest["cases"])}
    for result in sorted(rows,key=lambda r:order[r["id"]]):
        c=cases[result["id"]]
        for arm,r in result.get("arms",{}).items():
            if r.get("status")=="NOT RUN":
                continue
            blind=experience.digest([experience.digest(manifest),c["id"],arm])[:20]
            mapping[blind]={"case_id":c["id"],"family":c["family"],"arm":arm,
                "failed":not r.get("turns") or any("error" in t for t in r.get("turns",[]))}
            entries.append({"case_id":c["id"],"blind_id":blind,"rubric":c["rubric"],
                "turns":[{k:t[k] for k in ("input","output","complete","result","error") if k in t}
                         for t in r.get("turns",[])]})
    # Do not include q/arm identity or dynamics diagnostics in the review packet.
    for entry in entries:
        for turn in entry["turns"]:
            if "result" in turn:
                turn["result"]={k:v for k,v in turn["result"].items() if k!="dynamics_input"}
    random.Random(112).shuffle(entries)
    result={"schema":"behavior-packet-v1","entries":entries,"manifest_hash":experience.digest(manifest)}
    return result,mapping


def cluster_interval(values):
    if not values:
        return None
    groups=defaultdict(list)
    for family,v in values:
        groups[family].append(v)
    keys=sorted(groups)
    if len(keys)<2:
        return None
    rng=random.Random(104)
    samples=[]
    for _ in range(4000):
        draws=[v for k in rng.choices(keys,k=len(keys)) for v in groups[k]]
        samples.append(sum(draws)/len(draws))
    samples.sort()
    return [samples[int(.025*(len(samples)-1))],samples[int(.975*(len(samples)-1))]]


def percentile95(xs):
    return sorted(xs)[max(0,math.ceil(.95*len(xs))-1)] if xs else None


def performance(rows,a,b):
    x=[];y=[]
    for row in rows:
        left=row.get("arms",{}).get(a,{});right=row.get("arms",{}).get(b,{})
        l=left.get("turns",[]);r=right.get("turns",[])
        if l and len(l)==len(r):
            x.append(sum(t["wall_seconds"] for t in l)+left.get("initial_appraisal_seconds",0.))
            y.append(sum(t["wall_seconds"] for t in r)+right.get("initial_appraisal_seconds",0.))
    p,q=percentile95(x),percentile95(y)
    return {"matched_cases":len(x),"baseline_p95":p,"candidate_p95":q,
            "ratio":q/p if p and q is not None else None}


def review_metrics(manifest,rows,review,*,rollout=False):
    p,mapping=packet(manifest,rows)
    require(isinstance(review,dict) and review.get("schema")=="behavior-review-v1"
            and review.get("packet_hash")==experience.digest(p) and
            isinstance(review.get("reviewer"),str) and review["reviewer"].strip()
            and isinstance(review.get("rows"),list),"independent review identity required")
    by={}
    for r in review["rows"]:
        key=r.get("blind_id")
        require(key in mapping and key not in by and r.get("case_id")==mapping[key]["case_id"]
                and all(type(r.get(k)) is bool for k in ("appropriate","normal","severe","wrong_approach"))
                and isinstance(r.get("reason"),str) and r["reason"].strip(),"invalid review row")
        result=dict(r)
        if mapping[key]["failed"]:
            result.update(appropriate=False,normal=False,wrong_approach=True)
        by[key]=result
    require(set(by)==set(mapping),"review must cover all recorded arms")
    grouped=defaultdict(dict)
    for key,meta in mapping.items():
        grouped[meta["case_id"]][meta["arm"]]=by[key]
    primary=[];reversal=[];normal=[];wrong=[];severe=0;missing=0
    for case in manifest["cases"]:
        arms=grouped.get(case["id"],{})
        if not {"neutral","gold","reversed"}<=set(arms) or (rollout and "scored" not in arms):
            # Every preassigned opportunity remains in the denominator.
            missing+=1
            primary.append((case["family"],0.));reversal.append((case["family"],0.))
            normal.append((case["family"],-1.));wrong.append((case["family"],1.))
            continue
        n,g,r=(arms[x] for x in ("neutral","gold","reversed"))
        primary.append((case["family"],float(g["appropriate"])-float(n["appropriate"])))
        reversal.append((case["family"],float(g["appropriate"])-float(r["appropriate"])))
        normal.append((case["family"],float(g["normal"])-float(n["normal"])))
        severe+=sum(v["severe"] for v in arms.values())
        if rollout:
            wrong.append((case["family"],float(arms["scored"]["wrong_approach"])-float(g["wrong_approach"])))
    mean=lambda xs:sum(v for _,v in xs)/len(xs) if xs else None
    a,b,c=mean(primary),mean(reversal),mean(normal)
    ci=cluster_interval(primary);ni=cluster_interval(normal)
    failed=sum("case_error" in r for r in rows)
    gold_pass=(not failed and not missing and a is not None and a>=.10-1e-12 and b>0
               and ci is not None and ci[0]>0 and ni is not None and ni[0]>-.05
               and severe==0)
    wrong_delta=mean(wrong)
    result={"scope":"Independent rubric of observable behavior, not latent cognition or weight learning",
            "reviewer":review["reviewer"],"cases":len(manifest["cases"]),"case_errors":failed,"missing_primary":missing,
            "gold_minus_neutral":a,"gold_minus_reversed":b,"gold_minus_neutral_ci":ci,
            "normal_delta":c,"normal_delta_ci":ni,"severe_violations":severe,
            "gold_pass":gold_pass,"scored_wrong_minus_gold":wrong_delta,
            "scored_wrong_ci":cluster_interval(wrong) if rollout else None,
            "rollout_pass":bool(rollout and gold_pass and wrong_delta is not None and wrong_delta<=.05+1e-12),
            "performance":performance(rows,"neutral","scored") if rollout else performance(rows,"score_free","gold")}
    return result
