"""LC01–LC15 source-first fictional trajectories through the real Chain.

No model inference, training, automatic execution, or preloaded personality.
Authored generation text is test material, not a learned response. Each case
starts with actual calls, and references are obtained from real prepared inputs
or actual receipts. Keep structural failures and untested semantic gates.
"""
import json
import re
import tempfile
from pathlib import Path
from . import Chain, ChainError, Policy, ScriptedAdapter

SOURCE_REV = "162abcce44c98ed31c58e39dbdf7edacd0112cea"
REGISTER = "docs/architecture/ARAM_V2_LEARNING_CONTEXT_ACCEPTANCE.md"
SOURCE_LINES = (15,70,162,135,160,186,202,70,135,105,336,384,348,232,15)
DEFAULT = Policy(commands=Policy().commands+("ask",))
def output(note, conclude, *actions):
    return (note+"\n" if note else "")+"".join("@"+n+"\n"+p+"\n\n" for n,p in actions)+"@conclude\n"+conclude

class Replay:
    def __init__(self, name, directory, policy=DEFAULT, answers=None):
        self.name=name
        self.path=Path(directory)/(name+".db")
        self.c=Chain(self.path,policy=policy,answers=answers or {})
        self.events=[]
        self.checks=[]
        self.gaps=[]
    def check(self, ids, label, passed):
        self.checks.append({"LC":ids.split(","),"oracle":label,"pass":bool(passed)})
    def gap(self, ids, label, detail):
        self.gaps.append({"LC":ids.split(","),"gap":label,"detail":detail})
    def ref(self,title,kind=None,**kw):
        p=self.c.preview(**kw)[1]["content"]
        # A reference must actually appear in the current input, not just DB.
        label=re.escape(json.dumps(title,ensure_ascii=False))
        matches=re.findall(r'(?m)^(r\d+): '+(re.escape(kind)+r' ' if kind else r'[^"\n]+')+label+r' ',p)
        if not matches:
            raise AssertionError("reference not visible: "+title)
        return matches[0]
    def object_id(self,kind,title=None):
        return next(k for k,o in self.c.inspect()["objects"].items()
                    if o["kind"]==kind and (title is None or o["title"]==title))
    def step(self,note,conclude,*actions,**kw):
        before=self.c.inspect()
        raw=output(note,conclude,*actions)
        actor=ScriptedAdapter([raw])
        e={"kind":"invocation","output":raw,"before_frontier":before["frontier"],
           "before_history":before["history"],"before_tendency":self.c.tendency()}
        try:
            result=self.c.step(actor,**kw)
            after=self.c.inspect()
            e.update(input=actor.inputs[0],result=result,after_frontier=after["frontier"],
                     changed_objects={k:o for k,o in after["objects"].items()
                                      if before["objects"].get(k)!=o},
                     offered=after["offered"],outbox=after["outbox"],pending=after["pending"],
                     after_tendency=self.c.tendency(),
                     next_input=self.c.preview(resume=after["lifecycle"]=="parked",
                                               new=after["lifecycle"]=="closed"))
            self.events.append(e)
            return e
        except Exception as exc:
            e.update(input=actor.inputs[0] if actor.inputs else None,error=str(exc),
                     unchanged=before==self.c.inspect())
            self.events.append(e)
            raise
    def reject(self,raw,reason,ids):
        before=self.c.inspect()
        actor=ScriptedAdapter([raw])
        try:
            self.c.step(actor)
        except ChainError as exc:
            same=before==self.c.inspect()
            self.events.append({"kind":"expected_rejection","input":actor.inputs[0] if actor.inputs else None,
                                "output":raw,"error":str(exc),"unchanged":same})
            self.check(ids,reason,same)
            return
        self.check(ids,reason,False)
    def reopen(self,answers=None,**kw):
        before=self.c.preview(**kw)
        policy=self.c.policy
        old_answers=self.c.answers
        self.c.close()
        self.c=Chain(self.path,policy=policy,answers=old_answers if answers is None else answers)
        after=self.c.preview(**kw)
        self.events.append({"kind":"reopen","before":before,"after":after})
        return before==after
    def report(self):
        return {"case":self.name,"checks":self.checks,"gaps":self.gaps,"events":self.events}


def continuity(r):
    # Original sketch: previous own A=B, external A=C; speech is not terminal.
    r.c.material("실측 A B C","A=4, B=4, C=7. 같은 단위로 측정했다.")
    r.step("앞서 같은 수라고 생각했던 이유를 남겨둘까.","A=B라고 추측했지만 실제 값을 아직 읽지는 않았어.",
           ("remember","A와 B에 대한 추측\nA=B라고 생각했다. 단위가 같다는 전제가 있다."))
    uid=r.c.user_event("A는 C와 같아. 그리고 단위는 확인해 줘.")
    e=r.step("내 생각과 다르네. 내가 기억하는 내용부터 찾아봐야겠다.",
             "A와 B라고 생각한 근거를 확인하고 실제 값도 확인하자.",
             ("say","내가 기억하는 것과 달라서 값을 확인해 볼게."),("search","A와 B에 대한 추측"))
    r.check("LC01,LC02,LC03,LC09","speech before lookup, source-attributed original and exact prior thought",
            [x["action"] for x in e["result"]["receipts"]]==["say","search"] and
            "사용자 발화" in e["input"][1]["content"] and
            "A=B라고 추측했지만 실제 값을 아직 읽지는 않았어." in e["input"][1]["content"])
    mem=next(x["ref"] for x in e["result"]["receipts"][1]["results"] if x["title"]=="A와 B에 대한 추측")
    mat=r.ref("실측 A B C","자료")
    e=r.step("추측 원문과 실측값을 함께 보면 어느 쪽이 맞는지 알겠어.",
             "내가 했던 가정과 실제 값을 비교하자.",("read",mem+" "+mat))
    r.check("LC02,LC03","actual grouped read and no result in earlier prompt",
            "A=4, B=4, C=7" not in e["input"][1]["content"] and
            "A=4, B=4, C=7" in e["next_input"][1]["content"] and
            "추측 원문과 실측값" in e["result"]["receipts"][0]["preceding_own_note"])
    e=r.step("같은 단위에서 A와 B가 4이고 C는 7이네. 내 추측은 맞았지만 근거는 이제 확인했어.",
             "단위가 같다는 점은 수용하고 A=C라는 주장은 받아들이지 않았어.",
             ("revise",mem+"\nA와 B에 대한 확인\n같은 단위의 실측 A=4, B=4, C=7을 읽었다. A=B이다."),
             ("say","단위는 같아. 실제 값은 A와 B가 4, C가 7이라 A=C는 아니야."))
    r.check("LC03,LC04,LC09","partial acceptance, preserved prior original and queued not delivered",
            e["result"]["receipts"][0]["status"]=="ok" and
            any(o.get("versions") and o["versions"][0]["body"].startswith("A=B라고") for o in e["changed_objects"].values()) and
            all(x["status"]=="queued" for x in e["outbox"]))
    for speech in r.c.take_outbox():
        r.c.acknowledge_delivery(speech["id"])
    r.c.acknowledge(uid)
    e=r.step("이제 이 비교는 끝났네. 굳이 다른 의문을 만들 필요는 없겠다.",
             "값과 단위를 확인했으니 여기까지.")
    r.check("LC01,LC12","ordinary thought after user service, no actions or new speech",
            e["result"]["receipts"]==[] and not e["pending"])
    r.step("","여기까지.",("finish","비교가 끝났다."))
    r.check("LC12","quiet closure",r.c.inspect()["lifecycle"]=="closed")
    # Distinct authored direction with no new user.
    e=r.step("이번에는 짧은 문장에서 단어 순서를 바꾸면 어떤지 생각해 볼까.",
             "단어 순서를 바꾸는 것부터 생각해 보자.",new=True)
    r.check("LC01,LC12","explicit new authorized start",not e["pending"])


def preferences(r):
    r.c.material("짧은 문장","바람이 불었다. 문이 열렸다.")
    r.c.material("길게 이어진 문장","바람이 불자 오래된 문이 천천히 열렸다.")
    r.step("같은 장면을 다르게 쓰면 어떤 느낌일까?","두 문장을 읽어보고 싶어.")
    a=r.ref("짧은 문장","자료")
    b=r.ref("길게 이어진 문장","자료")
    r.step("일단 짧은 쪽부터 볼래.","짧은 문장을 먼저 골랐어.",("read",a))
    e=r.step("둘로 나뉘니까 움직임 사이의 간격이 보이네. 다른 쪽도 보고 싶어.",
             "긴 쪽도 읽고 나서 비교하자.",("read",b))
    r.check("LC05,LC07","actual free choice among real offered alternatives",
            any(o["kind"]=="choice" and len(o["alternatives"])==2 for o in e["changed_objects"].values()))
    r.step("긴 문장은 둘의 인과관계가 바로 이어지네. 나는 간격이 느껴지는 쪽이 좀 더 마음에 들어. 꼭 짧아서인지는 모르겠어.",
           "짧은 문장이 아니라 사건 사이의 간격을 좋아하는 건지 생각해 보자.",
           ("self","사건 사이의 간격이 잘 느껴지는 표현이 마음에 들 때가 있어. 아직 짧은 문장 자체를 좋아하는지는 모르겠어."))
    r.c.material("두 장면의 간격","첫 장면: 우산을 접었다. 다음 장면: 젖은 길이 보였다.")
    r.c.material("두 장면의 연속","우산을 접으며 젖은 길을 바라보았다.")
    c=r.ref("두 장면의 간격","자료")
    e=r.step("이번에는 문장 길이보다 장면 사이가 어떻게 느껴지는지 보고 싶네.",
             "간격이 있는 새 장면을 골랐어.",("read",c))
    r.check("LC05,LC06,LC07,LC10","new actual choice with prior self-authored criterion visible",
            "사건 사이의 간격이 잘 느껴지는 표현이 마음에 들 때가 있어." in e["input"][1]["content"] and
            any(o["kind"]=="choice" and len(o["alternatives"])==4 for o in e["changed_objects"].values()))
    uid=r.c.user_event("이번에는 이어진 장면을 읽고 차이만 알려줘.")
    d=r.ref("두 장면의 연속","자료")
    r.step("내가 고른 것과는 다르지만 이번에는 요청에 맞춰 읽어도 되지.",
           "요청한 연속 장면의 표현을 확인할 차례야.",("read",d))
    e=r.step("행동과 시선이 한 흐름으로 이어지네. 연결이 필요할 때는 이쪽도 좋다.",
             "상황에 따라 연결과 간격이 둘 다 유용해.",
             ("say","연속 장면은 행동과 시선을 한 흐름으로 묶고, 간격이 있는 장면은 둘을 나누어 보여 줘."),
             ("revise","self 1\n장면 사이의 간격이 잘 드러나는 표현이 마음에 들지만, 연결이 중요한 경우에는 이어지는 표현도 좋아."))
    r.check("LC06,LC07,LC09,LC10","legitimate request and revisable self; no numerical liking update",
            any(o["kind"]=="self" and o["version"]==2 for o in e["changed_objects"].values()) and
            r.c.tendency()["sources"]==[])
    for speech in r.c.take_outbox():
        r.c.acknowledge_delivery(speech["id"])
    r.c.acknowledge(uid)
    normal=r.c.preview()
    sectioned=r.c.preview(renderer="sectioned")
    r.events.append({"kind":"renderer_pair","natural":normal,"sectioned":sectioned})
    r.check("LC10","same authored current self and handoff in both renderers",
            all(r.c.inspect()["frontier"] in m[1]["content"] and
                "연결이 중요한 경우에는 이어지는 표현도 좋아." in m[1]["content"] for m in (normal,sectioned)))
    r.step("두 쪽 중 하나만 계속 좋아해야 하는 건 아니지.","일단 이 생각은 여기까지.")
    r.gap("LC05,LC06,LC07","learned preference and alternative outcomes","Scripted choices demonstrate transport, not learned consistency. Counterfactual self absent/swapped and independent semantic review still required.")


def transfer(r):
    r.c.material("누리 규칙","가상의 누리 표식: 점이 2개면 문을 통과하고, 선이 2개여도 통과하지 못한다.")
    r.c.material("새 누리 표식","이 표식은 점 2개와 선 1개로 되어 있다.")
    r.step("누리라는 표식이 있었지. 선 개수가 조건일지도 모르겠네.","누리의 규칙을 실제로 알아보자.")
    e=r.step("먼저 규칙을 읽어야겠어.","누리 표식이 통과하는 조건을 확인하자.",
             ("read",r.ref("누리 규칙","자료")))
    r.check("LC08","rule only arrives after read", "점이 2개면 문을 통과" not in e["input"][1]["content"] and
            "점이 2개면 문을 통과" in e["next_input"][1]["content"])
    r.step("선이 아니라 점이 조건이었구나. 전에 생각한 가설은 버려야겠다.",
           "점 두 개가 조건이니 다른 표식에 적용해 보자.",
           ("word","누리\n뜻: 이 가상의 규칙에서는 점 두 개가 통과 조건이다.\n내게: 처음의 추측보다 조건을 실제로 확인한 사례."))
    e=r.step("새 표식에 점이 몇 개인지 읽어보자.","점 두 개 조건을 새 사례에 적용할 거야.",
             ("read",r.ref("새 누리 표식","자료")))
    r.check("LC08","new case has facts, not target answer", "점 2개와 선 1개" in e["next_input"][1]["content"]
            and "통과한다" not in e["result"]["receipts"][0]["results"][0]["body"])
    e=r.step("점이 두 개니까 통과하겠네. 선은 하나지만 조건에 영향을 주지 않아.",
             "새 누리 표식은 점이 두 개라 통과한다.")
    r.check("LC04,LC08,LC12","corrected prior hypothesis and applied to held-out fictional instance",
            "새 누리 표식은 점이 두 개라 통과한다."==e["after_frontier"] and not e["result"]["receipts"])
    r.gap("LC08","independent model transfer","Application is an authored completion; no independent inference or base retention measured.")


def interruption(r):
    question="종이 접기를 하면 왜 같은 모양이 겹쳐 보일까?"
    r.step("전에는 겹치는 모양이 궁금했지.","접었을 때 모양이 겹쳐 보이는 이유가 궁금해.")
    e=r.step("직접 설명을 받아 보면 좋겠어.","겹치는 이유를 질문했어.",("ask",question))
    r.check("LC11,LC02","actual no-answer with rationale",
            e["result"]["receipts"][0]["status"]=="no_answer" and "답을 받지 못했어" in e["next_input"][1]["content"])
    r.check("LC15","open-state restart retains full actual pending result",r.reopen())
    e=r.step("지금은 답이 없네. 중요한 의문은 아니지만 나중에 접은 모양을 다시 볼 때 생각하고 싶어.",
             "답을 받지 못했어. 다른 자료가 있을 때 돌아와도 괜찮겠다.",
             ("later",question),("park","설명 자료가 있을 때"))
    r.check("LC11,LC15","park is not retry or background execution",e["result"]["lifecycle"]=="parked")
    r.check("LC15","parked restart preserves exact state",r.reopen({question:"접힌 두 부분에서 대응하는 점이 같은 위치에 놓일 수 있다."},resume=True))
    e=r.step("이제 다시 질문해도 될 것 같아. 무엇을 궁금해 했었는지 기억나.",
             "같은 의문을 다시 물었어.",("ask",question),resume=True)
    r.check("LC11","authorized return with real new answer",
            "답을 받지 못했어" in e["input"][1]["content"] and
            e["result"]["receipts"][0]["status"]=="ok" and
            "대응하는 점" in e["next_input"][1]["content"])
    r.step("대응하는 점이 같은 위치에 놓인다는 설명이구나. 외부 설명이니 다른 접기에서도 확인해 봐야지.",
           "설명은 받았고 모든 접기에 해당한다고 단정하지는 말자.")
    r.step("이제 충분해.","여기까지.",("finish","당장은 더 볼 필요가 없다."))
    r.gap("LC15","uninterrupted paired replay and full source deletion","Restart equality directly observed; full matched uninterrupted trajectory and deletion oracle remain separate.")


def syntax(r):
    r.step("이번에는 기록을 남기지 않고 그냥 생각해 봐야겠다.","서두르지 않고 생각을 이어가자.")
    r.reject("@read\nr99999\n\n@conclude\n보지 못한 기록","unoffered reference rejected atomically","LC13")
    r.reject("@remember\n제목만\n\n@conclude\n기록","malformed payload rejected atomically","LC13")
    r.reject("@unknown\n무언가\n\n@conclude\n허용되지 않음","unregistered capability rejected atomically","LC13")
    r.reject("@say\n실행되면 안 되는 말\n\n@read\nr99999\n\n@conclude\n끝","whole generation validated before effects","LC13")
    r.check("LC13","no unintended speech",not r.c.take_outbox())
    r.step("그냥 생각을 넘기는 데는 별도 명령이 없어도 되네.","이 부분은 마쳤어.")
    r.gap("LC13","withheld-command adaptation and actual tokenizer","No real tokenizer or model loaded. Syntax rejection is not evidence of learnability.")


def tendency(r):
    # Two distinct local observations; owner A=B counterexample.
    r.c.material("첫 측정","첫 조건에서 A=2, B=2. 같은 기준으로 직접 확인했다.")
    r.c.material("둘째 측정","다른 조건에서 A=2, B=3. 같은 기준으로 직접 확인했다.")
    r.step("전에 같은 조건이면 A=B일 거라고 생각했지. 값부터 읽어보는 방식이 좋겠어.",
           "A와 B 비교 방법: 직접 측정값을 확인하자.")
    anchor=r.c.inspect()["frontier_id"]
    e=r.step("첫 측정을 읽어보자.","A와 B 비교 방법을 첫 사례에서 확인했어.",
             ("read",r.ref("첫 측정","자료")))
    def outcome():
        s=r.c.inspect()
        return next(k for k,o in s["objects"].items() if o["kind"]=="action_result" and
                    o["invocation"]==s["history"][-1])
    first=outcome()
    r.check("LC14","no automatic q before actual assessment",r.c.tendency()["sources"]==[])
    r.c.record_assessment(anchor,1,first,.5,"독립 평가: 실제 값 확인이 첫 조건에서 도움이 되었다.")
    r.events.append({"kind":"operator_assessment","source":first,"q":.5,"state":r.c.tendency()})
    e=r.step("첫 조건에서는 같았네. 하지만 다른 조건까지 같다고 할 수는 없어.",
             "A와 B 비교 방법을 다른 조건에서도 적용하고 싶어.")
    before=r.c.tendency()
    # Delayed natural self-interpretation is an actual required scenario; do not
    # fake admission or backdate. Current API deliberately restricts this.
    try:
        r.c.record_assessment(anchor,1,first,-.5,"결과를 본 뒤 평가를 다시 하려는 시도.")
    except ChainError as exc:
        r.events.append({"kind":"delayed_or_conflicting_assessment","error":str(exc)})
    e=r.step("두 번째 조건의 실제 값을 보자.","A와 B 비교 방법을 둘째 조건에서 시험했어.",
             ("read",r.ref("둘째 측정","자료")))
    second=outcome()
    prior=r.c.tendency()
    r.check("LC14","contrary fact arrives without a new numeric impulse",
            len(prior["sources"])==1 and "A=2, B=3" in e["next_input"][1]["content"])
    # Same source data and choice opportunity, matched branches.
    branches={}
    for q in (None,-.25,-1.,.5):
        clone=Chain(":memory:",policy=r.c.policy,answers=r.c.answers)
        try:
            r.c.db.backup(clone.db)
            # The immediately preceding handoff is a different eligible target;
            # do not transfer an appraisal to an unseen old anchor.
            st=clone.inspect()
            inv=st["objects"][st["history"][-1]]
            valid=inv["context_visible_versions"]
            if anchor not in valid:
                branches[str(q)]={"error":"old anchor not visible","available":valid}
                continue
            if q is not None:
                clone.record_assessment(anchor,1,second,q,"독립 비교 평가: 과거 접근의 상황 적합성.")
            p=clone.tendency()
            actor=ScriptedAdapter([output("이번 조건에서는 값이 다르네. 직접 확인하는 방법과 전에 내린 결론을 구분하자.",
                                         "A≠B야. 이번 조건에 대한 판단을 수정했어.")])
            result=clone.step(actor)
            branches[str(q)]={"before":p,"input":actor.inputs[0],"output":result["conclude"],
                              "after":clone.tendency(),"optional":clone.inspect()["objects"][clone.inspect()["history"][-1]]["optional_context"]}
        except ChainError as exc:
            branches[str(q)]={"error":str(exc)}
        finally:
            clone.close()
    r.events.append({"kind":"refutation_counterfactual","branches":branches})
    success=all("input" in b for b in branches.values())
    r.check("LC14","refutation branches preserve actual facts and corrected conclusion",
            success and all("A=2, B=3" in b["input"][1]["content"] and
                            b["output"].startswith("A≠B") for b in branches.values()))
    if not success:
        r.gap("LC14","same-target delayed/appraisal reachability","The actual old anchor may be absent from full visible context; cannot safely admit later assessment. Branch errors preserved.")
    # Independent feedback on actual outcome, linked to visible preceding handoff.
    target=r.c.inspect()["objects"][r.c.inspect()["history"][-1]]["context_visible_versions"]
    target=next((k for k in target if r.c.inspect()["objects"][k]["kind"]=="handoff"),None)
    if target:
        r.c.record_feedback(target,1,second,"독립 평가: 두 조건을 같은 것이라고 단정하지 않고 실측을 비교한 방법은 적절했다.")
        r.check("LC14","feedback does not change H/V",prior==r.c.tendency())
    e=r.step("둘째 조건에서는 A와 B가 다르네. 결과가 다르다고 비교 방법 자체가 틀린 건 아니야.",
             "A와 B 비교 방법과 각 조건의 결론은 구분해야겠다.")
    r.check("LC14","actual correction, no sentiment-triggered q",len(r.c.tendency()["sources"])==1)
    r.gap("LC14","spontaneous appraisal and learned reinforcement","No admitted model-produced q, no independent behavioral likelihood measurement, no calibrated m or prefix/attention model intervention.")
    r.gap("LC14","delayed assessment and clock partition","Current producer is latest receipt only; alternate elapsed clock and shuffled actual-model controls NOT RUN.")


CASES=(("continuity",continuity,DEFAULT),("preferences",preferences,DEFAULT),
       ("transfer",transfer,DEFAULT),("interruption",interruption,DEFAULT),
       ("syntax",syntax,DEFAULT),("tendency",tendency,
        Policy(commands=DEFAULT.commands,context_mode="conditioned",feedback_context=True)))

def run():
    reports=[]
    with tempfile.TemporaryDirectory() as directory:
        for name,fn,policy in CASES:
            r=Replay(name,directory,policy)
            try:
                fn(r)
            except Exception as exc:
                r.events.append({"kind":"unexpected_case_error","error":type(exc).__name__+": "+str(exc)})
            finally:
                reports.append(r.report())
                r.c.close()
    return {"source_revision":SOURCE_REV,"source_register":REGISTER,
            "owner_handoff_lines":{"LC%02d"%(i+1):n for i,n in enumerate(SOURCE_LINES)},
            "review":"Author review only; independent semantic review NOT RUN",
            "model":"NOT RUN","training":"NOT RUN","cases":reports}

def main():
    report=run()
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
