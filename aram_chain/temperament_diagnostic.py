"""Controlled natural-language appraisal trajectories through the real Chain.
Fixed experimental temperament rates; no automatic trait learning or real model.
"""
import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path
from contextlib import closing
from . import Chain, Policy, ChainError, ScriptedAdapter, Generation, dynamics
from .learning_diagnostic import output

PROFILES={"slow":(.5,.5),"baseline":(1.,1.),"fast":(2.,2.),"asymmetric":(.5,2.)}
ANCHOR="표현 구분 방법"
OBSERVATIONS=(
    ("관찰 하나","두 장면의 경계가 명확히 구분된다.","이 경우 표현 구분 방법은 도움이 되었어.",.8),
    ("관찰 둘","경계를 나누자 같은 장면의 연결이 사라졌다.","이 경우 표현 구분 방법은 적합하지 않았어.",-.8),
    ("관찰 셋","구분된 표현에서 서로 다른 화자의 역할이 드러난다.","이 경우 표현 구분 방법을 다시 활용할 만해.",.8),
)
def review(bundle):
    # Independently specified controlled-world labels; not a semantic model.
    valid=bundle["target"]["body"]==ANCHOR and bundle["proposal"] is not None and any(
        bundle["q"]==q and bundle["proposal"]["own_excerpt"]==own and
        len(bundle["evidence"])==1 and bundle["evidence"][0]["body"]==body
        for _,body,own,q in OBSERVATIONS)
    return {"verdict":"eligible" if valid else "unknown","reviewer":"controlled temperament rubric",
            "reason":"관찰과 국소 해석의 방향이 일치" if valid else "근거가 불충분"}
def propose(bundle):
    # Match exact actual authored spans; unsupported prose produces no proposal.
    for _,body,own,q in OBSERVATIONS:
        if any(own in t for t in bundle["own_text"]) and any(body==e["body"] for e in bundle["evidence"]):
            return {"q":q,"reason":"실제 관찰에 대한 국소 해석","own_excerpt":own,"evidence_excerpt":body}
    return None

def run_profile(path, rates):
    policy=Policy(context_mode="conditioned",assessment_mode="reviewed",
                  kappa_positive=rates[0],kappa_negative=rates[1])
    points=[]; events=[]
    c=Chain(path,policy=policy,reviewer=review)
    def sample(label):
        p=c.tendency()
        points.append({"turn":p["clock"],"H":p["H"],"V":p["V"],"phase":label})
    def step(note="",conclude="표현 구분 방법을 생각하고 있어.",*actions):
        actor=ScriptedAdapter([output(note,conclude,*actions)])
        result=c.step(actor)
        events.append({"kind":"turn","input":actor.inputs[0],"output":actor.outputs[0] if hasattr(actor,"outputs") and isinstance(actor.outputs,list) and actor.outputs else output(note,conclude,*actions),
                       "result":result,"state":c.tendency()})
        sample("turn")
        return result
    def ref(k):
        s=c.inspect()
        if k in s["aliases"]:
            return s["aliases"][k]
        import re
        title=json.dumps(s["objects"][k]["title"],ensure_ascii=False)
        m=re.search(r'(?m)^(r[0-9]+): [^\n]*'+re.escape(title)+r' ',c.preview()[1]["content"])
        assert m, title
        return m[1]
    try:
        step("",ANCHOR)
        anchor=c.inspect()["frontier_id"]
        for i,(title,body,own,q) in enumerate(OBSERVATIONS):
            if i:
                # Explicit full reread of the original target before reading a
                # distinct observation; it stays the same version throughout.
                step("원래 방법을 찾자.","원래 관찰을 다시 살펴보자.",("search",ANCHOR))
                # The original target has a unique title; verify it is among the actual offers.
                step("원래 방법을 다시 읽는다.","표현 구분 방법을 다시 시험하자.",("read",ref(anchor)))
            material=c.material(title,body)
            step("실제 관찰을 읽어 보자.","표현 구분 방법을 시험했어.",("read",ref(material)))
            s=c.inspect()
            receipt=next(k for k,o in s["objects"].items() if o["kind"]=="action_result" and o["invocation"]==s["history"][-1])
            step(own,"표현 구분 방법을 더 생각해보자.")
            interpreted=c.inspect()["history"][-1]
            before=c.tendency()
            ticket=c.prepare()
            eid=c.assess_interpretation(anchor,1,receipt,interpreted,proposer=propose)
            after=c.tendency()
            record=c.inspect()["objects"][eid]
            assert record["q"]==q and record["proposal"]["own_excerpt"]==own
            assert record.get("rate_multiplier",1.)==rates[0 if q>0 else 1]
            assert math.isclose(before["H"],after["H"],abs_tol=1e-12)
            assert after["clock"]==before["clock"]
            assert (after["V"]>0)==(q>0)
            frozen=c.inspect()
            assert c.assess_interpretation(anchor,1,receipt,interpreted,proposer=propose)==eid
            assert c.inspect()==frozen
            try:
                c.submit(ticket,Generation(output("",ANCHOR),True))
                raise AssertionError("stale ticket accepted")
            except ChainError:
                pass
            events.append({"kind":"accepted_natural_appraisal","q":q,"record":record,"before":before,"after":after})
            sample("q="+str(q))
            c.withdraw_material(material)
            for _ in range(4): step("","표현 구분 방법을 생각하고 있어.")
        state=c.inspect();p=c.tendency();c.close()
        c=Chain(path,policy=policy,reviewer=review)
        assert c.inspect()==state and c.tendency()==p
        # Policy changes affect future appraisal admissions only. Replaying
        # existing assessments must retain the original per-event time scale.
        c.policy=replace(policy,kappa_positive=4.,kappa_negative=.25)
        assert c.tendency()==p
        c.policy=policy
        # Original target deletion invalidates its derived state.
        c.delete(anchor)
        assert c.tendency()["H"]==c.tendency()["V"]==0
        return {"rates":list(rates),"points":points,"events":events,"reopen":True,"deletion":True}
    finally:
        c.close()

def run():
    with tempfile.TemporaryDirectory() as d:
        results={name:run_profile(Path(d)/(name+".db"),rates) for name,rates in PROFILES.items()}
    first={name:next(e for e in r["events"] if e["kind"]=="accepted_natural_appraisal") for name,r in results.items()}
    assert first["fast"]["after"]["V"]>first["baseline"]["after"]["V"]>first["slow"]["after"]["V"]
    assert first["asymmetric"]["after"]["V"]==first["slow"]["after"]["V"]
    return {"profiles":results,"model":"NOT RUN","proposer":"scripted text-linked","review":"controlled world rubric"}

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
