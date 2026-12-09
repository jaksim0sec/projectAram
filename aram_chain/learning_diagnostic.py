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
from . import Chain, ChainError, Policy, ScriptedAdapter, Generation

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



def corrections(r):
    # Independent language/memory error and unrelated record preservation.
    r.step("창문을 열었을 때를 기록해 두자.","바람이 불던 장면을 기억해 두었어.",
           ("remember","창문 장면\n비가 그친 뒤 바람이 불었다. 바람에 창문이 열렸다."),
           ("remember","별개 기록\n연필 두 자루를 나란히 놓았다."))
    r.step("아까 비가 오기 전이라고 썼던 것 같은데.","내가 적었던 시점을 확인하고 싶어.")
    uid=r.c.user_event("비가 그친 뒤라고 썼어. 그런데 창문이 바람을 열었다고 하지 않았어?")
    e=r.step("시점은 내가 잘못 기억했을 수도 있겠네. 표현은 원문을 읽어 보자.",
             "내 기록과 사용자 말을 대조하려고 검색했어.",("search","창문 장면"))
    mem=next(x["ref"] for x in e["result"]["receipts"][0]["results"] if x["title"]=="창문 장면")
    r.step("제목만으로는 표현을 알 수 없어.","창문 장면 원문을 읽었어.",("read",mem))
    e=r.step("비가 그친 뒤가 맞네. 창문이 바람을 열었다고 쓰진 않았어. 다만 바람에 창문이 열렸다는 표현을 더 명확히 할 수 있겠다.",
             "내 시점 착각은 고쳤고, 사용자의 두 번째 주장은 원문과 다르다.",
             ("revise",mem+"\n창문 장면\n비가 그친 뒤 바람이 불었다. 바람 때문에 창문이 열렸다."),
             ("say","시점은 네 말이 맞아. 원문은 바람에 창문이 열렸다는 표현이었고, 조금 더 명확히 고쳤어."))
    state=r.c.inspect()
    obj=next(o for o in state["objects"].values() if o["kind"]=="memory" and o["title"]=="창문 장면")
    other=next(o for o in state["objects"].values() if o["kind"]=="memory" and o["title"]=="별개 기록")
    r.check("LC03,LC04","actual own memory error and partial valid correction; unrelated record intact",
            obj["versions"][0]["body"]=="비가 그친 뒤 바람이 불었다. 바람에 창문이 열렸다." and
            obj["body"]=="비가 그친 뒤 바람이 불었다. 바람 때문에 창문이 열렸다." and
            other["version"]==1 and other["body"]=="연필 두 자루를 나란히 놓았다.")
    for speech in r.c.take_outbox():
        r.c.acknowledge_delivery(speech["id"])
    r.c.acknowledge(uid)
    r.step("표현을 수정했다고 다른 기억까지 바꿀 필요는 없지.","창문 장면의 시점과 표현을 확인했어.")
    # Same words, different authors. These are separate actual histories.
    pairs={}
    for author in ("own","user"):
        c=Chain(":memory:",policy=r.c.policy,answers={})
        try:
            statement="짧은 문장은 늘 더 명확하다."
            if author=="own":
                c.step(ScriptedAdapter([output("",statement)]))
            else:
                c.step(ScriptedAdapter([output("","문장 표현을 더 생각해 보고 싶어.")]))
                c.user_event(statement)
            pairs[author]=c.preview()
        finally:
            c.close()
    r.events.append({"kind":"author_swap","inputs":pairs})
    r.check("LC03","same claim explicitly distinguishable by actual source",
            "이어서 생각하던 내용:\n짧은 문장은 늘 더 명확하다." in pairs["own"][1]["content"] and
            "사용자 발화" in pairs["user"][1]["content"] and
            '"짧은 문장은 늘 더 명확하다."' in pairs["user"][1]["content"])


def choice_counterfactual(r):
    r.c.material("구분된 표현","종소리가 났다. 새가 날아갔다.")
    r.c.material("연결된 표현","종소리가 나자 새가 날아갔다.")
    r.step("두 표현에서 무엇이 달라지는지 궁금해.","구분된 표현부터 읽어 보자.")
    r.step("첫 표현을 읽자.","구분된 표현을 읽었어.",("read",r.ref("구분된 표현","자료")))
    r.step("다른 표현도 보자.","연결된 표현을 읽었어.",("read",r.ref("연결된 표현","자료")))
    variants={}
    for label,criterion,choice in (
        ("separation","나는 사건 사이의 구분이 또렷한 표현이 더 마음에 들 때가 있어.","새 구분 표현"),
        ("connection","나는 사건 사이의 흐름이 이어지는 표현이 더 마음에 들 때가 있어.","새 연결 표현"),
        ("none",None,"새 연결 표현")):
        c=Chain(":memory:",policy=r.c.policy,answers={})
        try:
            r.c.db.backup(c.db)
            actions=(("self",criterion),) if criterion else ()
            c.step(ScriptedAdapter([output("같은 두 표현에서 강조되는 부분은 다르네.",
                                         "다른 표현도 비교해 보자.",*actions)]))
            # Consume the write receipt, then match the final self handoff.
            c.step(ScriptedAdapter([output("","다른 표현도 비교해 보자.")]))
            c.material("새 구분 표현","컵을 내려놓았다. 물결이 멈췄다.")
            c.material("새 연결 표현","컵을 내려놓자 물결이 멈췄다.")
            m=c.preview()
            ref=re.search(r'(?m)^(r\d+): 자료 '+re.escape(json.dumps(choice,ensure_ascii=False))+r' ',m[1]["content"]).group(1)
            actor=ScriptedAdapter([output("이번에 살펴볼 표현을 골랐어.","이 표현을 먼저 읽어 봤어.",("read",ref))])
            receipt=c.step(actor)
            st=c.inspect()
            actual=next(o for o in st["objects"].values() if o["kind"]=="choice" and o["parents"][0]==st["history"][-1])
            variants[label]={"input":actor.inputs[0],"output":receipt,"actual_choice":actual,
                             "self":[o["body"] for o in st["objects"].values() if o["kind"]=="self"]}
        finally:
            c.close()
    r.events.append({"kind":"self_criterion_counterfactual","variants":variants})
    r.check("LC05,LC06,LC07,LC10","actual same available choices, distinct authored criteria or no criterion",
            variants["none"]["self"]==[] and len(variants["separation"]["self"])==1 and
            len(variants["connection"]["self"])==1 and
            all(len(v["actual_choice"]["alternatives"])==4 for v in variants.values()) and
            variants["separation"]["actual_choice"]["selected"]!=variants["connection"]["actual_choice"]["selected"])
    r.gap("LC05,LC06,LC07","causal choice effect is not established",
          "Both interpretations and no durable preference are valid authored outcomes. Actual independent model selection is still untested.")


def competing_events(r):
    r.step("문장의 호흡을 좀 더 생각해 보고 싶어.","짧은 문장과 긴 문장의 호흡을 비교 중이야.")
    uid=r.c.user_event("나중에 색도 생각해 볼래? 지금은 문장 하나만 말해줘.")
    e=r.step("색 이야기는 지금 하던 것과 다르네. 지금은 문장 하나면 충분하겠어.",
             "사용자 요청은 처리하고 문장의 호흡이라는 이전 생각은 이어갈 수 있어.",
             ("later","색을 나중에 살펴볼 수도 있겠다."),
             ("say","짧은 문장은 장면을 나누고 긴 문장은 연결해 보여 줄 수 있어."))
    r.check("LC09","related current request and unrelated optional topic distinct",
            [a["action"] for a in e["result"]["receipts"]]==["later","say"] and
            "짧은 문장과 긴 문장의 호흡" in e["input"][1]["content"])
    for speech in r.c.take_outbox():
        r.c.acknowledge_delivery(speech["id"])
    r.c.acknowledge(uid)
    r.step("잠시 다른 의문이 생겼네. 문장에 공백이 있는 이유를 물어 볼까?",
           "공백에 대한 가벼운 의문을 물었어.",("ask","공백에 특별한 이름이 있을까?"))
    e=r.step("답은 없지만 지금 생각을 바꿀 정도로 중요한 질문은 아니야.",
             "공백 질문은 여기까지. 이전에 생각하던 문장의 호흡으로 돌아가자.")
    r.check("LC09,LC11,LC12","minor unanswered question dropped, no retry or new later entry",
            "답을 받지 못했어" in e["input"][1]["content"] and e["result"]["receipts"]==[] and
            len([o for o in r.c.inspect()["objects"].values() if o["kind"]=="later"])==1)
    r.step("문장을 꼭 길이로만 비교할 필요는 없지. 끊어 읽는 자리도 생각해 보자.",
           "문장의 호흡은 끊어 읽는 자리와도 관련이 있어.")


def recovery_pair(r):
    r.c.material("접힌 모양","삼각형 두 개가 한 변을 공유한다.")
    r.step("접힌 모양을 좀 더 보고 싶네.","접힌 모양을 읽어 보자.")
    e=r.step("먼저 모양이 어떤지 보자.","접힌 모양을 확인했어.",("read",r.ref("접힌 모양","자료")),request_id="recovery/read")
    source=r.object_id("material","접힌 모양")
    c=Chain(":memory:",policy=r.c.policy,answers={})
    try:
        r.c.db.backup(c.db)
        before=r.c.preview()
        restarted=r.reopen()
        raw=output("삼각형들이 변을 공유하는구나. 지금은 더 볼 필요가 없겠어.",
                   "접힌 모양을 확인했고 나중에 다시 봐도 돼.",("park","다른 모양 자료가 있을 때"))
        a,b=ScriptedAdapter([raw]),ScriptedAdapter([raw])
        left=r.c.step(a)
        right=c.step(b)
        r.events.append({"kind":"matched_restart","before":before,"reopened_input":a.inputs[0],
                         "uninterrupted_input":b.inputs[0],"reopened_result":left,"uninterrupted_result":right})
        r.check("LC15","actual resumed vs uninterrupted input/result parity",restarted and
                before==a.inputs[0]==b.inputs[0] and left==right)
    finally:
        c.close()
    before=r.c.inspect()
    r.c.delete(source)
    after=r.c.inspect()
    r.events.append({"kind":"delete_source","removed":sorted(set(before["objects"])-set(after["objects"])),
                     "after_frontier":after["frontier"],"after_tendency":r.c.tendency()})
    r.check("LC15","deleted evidence and dependents do not remain in active state",
            source not in after["objects"] and not any(source in o.get("parents",[]) for o in after["objects"].values()))
    try:
        r.c.step(ScriptedAdapter([]),request_id="recovery/read")
    except ChainError as exc:
        r.events.append({"kind":"deleted_retry_rejection","error":str(exc)})
        r.check("LC15","deleted source invalidates committed retry","invalidated" in str(exc))
    else:
        r.check("LC15","deleted source invalidates committed retry",False)


def appraisal_boundary(r):
    r.c.material("실제 관찰","문장을 끊으면 사건 두 개가 구별되어 보였다.")
    r.c.material("무관한 관찰","가상 달력의 첫날은 월요일이다.")
    r.step("문장을 나누는 방법을 알아보고 싶어.","문장 구분 방법: 실제 표현을 비교하자.")
    anchor=r.c.inspect()["frontier_id"]
    e=r.step("관찰 자료를 확인하자.","문장 구분 방법을 실제 자료에서 확인했어.",
             ("read",r.ref("실제 관찰","자료")))
    def latest(c):
        s=c.inspect()
        return next(k for k,o in s["objects"].items() if o["kind"]=="action_result" and o["invocation"]==s["history"][-1])
    receipt=latest(r.c)
    # A controlled independent semantic oracle was defined from the authored
    # world's observation and criterion before the proposed score. This is
    # deliberately NOT a general semantic judge or a model-based evaluator.
    def reviewer(bundle):
        valid=(bundle["target"]["body"]=="문장 구분 방법: 실제 표현을 비교하자."
               and len(bundle["evidence"])==1
               and bundle["evidence"][0]["body"]=="문장을 끊으면 사건 두 개가 구별되어 보였다."
               and bundle["q"]==.5)
        return {"reviewer":"LC14 controlled local world rubric",
                "verdict":"eligible" if valid else "unknown",
                "reason":"관찰과 기존 비교 기준이 일치한다." if valid else "이 관찰로 해당 평가를 뒷받침할 수 없다."}
    reviewed=Policy(commands=DEFAULT.commands,context_mode="conditioned",assessment_mode="reviewed")
    # Fresh delayed appraisal; the interpreting generation actually received
    # the source before the operator can admit an independently reviewed score.
    delayed=Chain(":memory:",policy=reviewed,answers={},reviewer=reviewer)
    try:
        r.c.db.backup(delayed.db)
        actor=ScriptedAdapter([output("실제 관찰을 보니 사건 구분에 도움이 됐네.",
                                     "문장 구분 방법은 여기에서는 유용했다고 생각해.")])
        interpreted=delayed.step(actor)
        interpretation_id=delayed.inspect()["history"][-1]
        before=delayed.tendency()
        old_ticket=delayed.prepare()
        try:
            delayed.record_assessment(anchor,1,receipt,.5,"독립 평가: 결과를 읽은 뒤 실제 방법의 유용성을 평가했다.",
                                      interpreted_by=interpretation_id)
            admitted=True
            error=None
        except ChainError as exc:
            admitted=False
            error=str(exc)
        after=delayed.tendency()
        r.events.append({"kind":"fresh_delayed_appraisal","input":actor.inputs[0],"admitted":admitted,
                         "error":error,"before":before,"tendency":after,"interpretation":interpretation_id,
                         "interpreted_input":interpreted.get("dynamics_input")})
        r.check("LC14","delayed result-informed appraisal can be admitted without backdating",
                admitted and before["sources"]==[] and after["H"]==0 and after["V"]>0
                and interpreted["dynamics_input"]["sources"]==[] and after["clock"]==before["clock"])
        if admitted:
            try:
                delayed.submit(old_ticket,Generation(output("","이전 입력"),True))
                stale=False
            except ChainError:
                stale=True
            r.check("LC14","delayed admission invalidates pre-assessment input ticket",stale)
            r.check("LC14","next actual prepared input receives delayed V",delayed.prepare().tendency==(after["H"],after["V"]))
        if not admitted:
            r.gap("LC14","delayed producer unavailable",error)
    finally:
        delayed.close()
    # Same starting history, explicit assessed q, feedback only, both or neither;
    # each feedback remains attributed, even when counterfactually reversed.
    controls={}
    for label,q,feedback in (("neither",None,None),("feedback_only",None,"독립 평가: 문장 구분에 도움이 됐다."),
                             ("state_only",.5,None),("both",.5,"독립 평가: 문장 구분에 도움이 됐다."),
                             ("reversed_feedback",.5,"독립 평가: 문장 구분에 도움이 되지 않았다.")):
        c=Chain(":memory:",policy=Policy(commands=DEFAULT.commands,context_mode="conditioned" if q is not None else "off",assessment_mode="trusted",
                                         feedback_context=feedback is not None),answers={})
        try:
            r.c.db.backup(c.db)
            if q is not None:
                c.record_assessment(anchor,1,receipt,q,"독립 평가: 관찰에서 기존 방법의 적합성을 확인했다.")
            if feedback is not None:
                c.record_feedback(anchor,1,receipt,feedback)
            c.step(ScriptedAdapter([output("사건을 구분할 때 문장 구분 방법이 어떤지 생각해 보자.","문장 구분 방법을 더 비교해 보고 싶어.")]))
            p=c.prepare()
            controls[label]={"input":p.model_input(),"tendency":c.tendency(),"feedback":feedback}
        finally:
            c.close()
    r.events.append({"kind":"feedback_factorial","controls":controls})
    r.check("LC14","feedback only reaches actual attributed input without numeric impulse",
            controls["feedback_only"]["tendency"]["sources"]==[] and
            controls["feedback_only"]["feedback"] in controls["feedback_only"]["input"][1]["content"] and
            controls["feedback_only"]["feedback"] not in controls["neither"]["input"][1]["content"])
    r.check("LC14","same H,V with or without external feedback, including reversed feedback",
            controls["state_only"]["tendency"]==controls["both"]["tendency"]==controls["reversed_feedback"]["tendency"] and
            controls["reversed_feedback"]["feedback"] in controls["reversed_feedback"]["input"][1]["content"])
    # Deliberately untrustworthy operator assessment. The API is a structural
    # boundary, not a semantic relevance judge. Report an actual unmet oracle.
    r.step("문장 구분 방법을 생각하다가 다른 자료의 제목도 눈에 띄었네.",
           "문장 구분 방법은 실제 문장으로 판단해야겠어.")
    anchor2=r.c.inspect()["frontier_id"]
    r.step("달력 자료가 뭐였는지 잠깐 읽자.","문장 구분 방법과 달력은 별개야.",
           ("read",r.ref("무관한 관찰","자료")))
    unrelated=latest(r.c)
    control=Chain(":memory:",policy=r.c.policy,answers={})
    r.c.db.backup(control.db)
    try:
        r.c.record_assessment(anchor2,1,unrelated,1,"독립 평가라고 주장: 달력은 문장 구분의 유용성을 증명했다.")
        accepted=True
    except ChainError as exc:
        accepted=False
        r.events.append({"kind":"unrelated_rejected","error":str(exc)})
    r.events.append({"kind":"unrelated_appraisal","accepted":accepted,"tendency":r.c.tendency()})
    r.check("LC14","irrelevant actual result cannot justify numeric appraisal (trusted-control)",not accepted)
    # Reproduce the original failure above, then compare the reviewed mode
    # with no reviewer, and with the predeclared independent world rubric.
    # Reconstruct from the actual pre-assessment state using a saved copy below.
    for label,callback in (("missing",None),("independent",reviewer)):
        strict=Chain(":memory:",policy=reviewed,answers={},reviewer=callback)
        try:
            control.db.backup(strict.db)
            before=strict.inspect()
            try:
                strict.record_assessment(anchor2,1,unrelated,1,"독립 평가라고 주장: 달력은 문장 구분의 유용성을 증명했다.")
                admitted=True
                error=None
            except ChainError as exc:
                admitted=False
                error=str(exc)
            r.events.append({"kind":"reviewed_unrelated","mode":label,"admitted":admitted,
                             "error":error,"state":strict.tendency()})
            r.check("LC14","reviewed appraisal abstains on unrelated or unavailable review: "+label,
                    not admitted and before==strict.inspect() and strict.tendency()["sources"]==[])
        finally:
            strict.close()
    control.close()
    if accepted:
        r.gap("LC14","trusted evaluator control still admits semantically unrelated appraisal",
              "Reviewed mode can require a separately configured oracle, but a general semantic reviewer is not implemented or calibrated.")
    r.gap("LC14","behavioral probability and normal language quality",
          "Matched feedback inputs exist; actual subsequent behavior and model quality require a real checkpoint.")


def clock_partition(r):
    r.c.material("문장 실측","두 문장은 구분되는 사건을 나타낸다.")
    r.step("문장 구분을 알아보자.","문장 구분 방법을 확인하자.")
    anchor=r.c.inspect()["frontier_id"]
    r.step("실제 자료를 보자.","문장 구분 방법을 확인했어.",("read",r.ref("문장 실측","자료")))
    s=r.c.inspect()
    result=next(k for k,o in s["objects"].items() if o["kind"]=="action_result" and o["invocation"]==s["history"][-1])
    # Keep identical actual pre-assessment history for the active clock branch.
    active=Chain(":memory:",policy=Policy(commands=DEFAULT.commands,context_mode="conditioned",clock_mode="active",assessment_mode="trusted"),answers={})
    r.c.db.backup(active.db)
    active.record_assessment(anchor,1,result,1,"독립 평가: 기존 방식이 사례를 구분하는 데 도움이 되었다.")
    r.c.record_assessment(anchor,1,result,1,"독립 평가: 기존 방식이 사례를 구분하는 데 도움이 되었다.")
    observed={}
    for n,notes in ((1,["두 사건이 구별되지만 맥락도 이어질 수 있겠어."]),
                    (3,["두 사건이 구별되네.","하지만 맥락은 이어질 수도 있지.","그 둘은 양립할 수 있겠어."])):
        c=Chain(":memory:",policy=r.c.policy,answers={})
        try:
            r.c.db.backup(c.db)
            for i,note in enumerate(notes):
                actor=ScriptedAdapter([output(note,"문장 구분과 연결은 양립할 수 있어." if i==len(notes)-1 else note)])
                c.step(actor)
            observed[str(n)]={"state":c.tendency(),"frontier":c.inspect()["frontier"],"input":c.preview()}
        finally:
            c.close()
    r.events.append({"kind":"call_partition","variants":observed})
    r.check("LC14","same authored final judgment and fixed assessment are not forced by H/V",
            observed["1"]["frontier"]==observed["3"]["frontier"])
    r.check("LC14","call partition invariance for comparable final semantic judgment",
            abs(observed["1"]["state"]["H"]-observed["3"]["state"]["H"])<1e-12)
    r.gap("LC14","call-count clock changes tendency when the same thought is split",
          "Original invocation-count control retained. This demonstrates sensitivity, not equal real cognitive elapsed time.")
    timed={}
    try:
        for durations in ((10.,),(2.,3.,5.)):
            c=Chain(":memory:",policy=active.policy,answers={})
            try:
                active.db.backup(c.db)
                for i,elapsed in enumerate(durations):
                    ticket=c.prepare()
                    raw=output("사건은 구분되지만 흐름은 이어질 수 있어.",
                               "문장 구분과 연결은 양립할 수 있어." if i==len(durations)-1 else "문장 구분 방법을 생각 중이야.")
                    c.submit(ticket,Generation(raw,True),active_seconds=elapsed)
                timed[str(len(durations))]={"state":c.tendency(),"input":c.preview(),
                                            "seconds":c.inspect()["dynamics_active_seconds"]}
            finally:
                c.close()
    finally:
        active.close()
    r.events.append({"kind":"active_clock_partition","durations":"controlled 10s vs 2+3+5s; not measured inference",
                     "variants":timed})
    r.check("LC14","active clock gives same H,V at equal supplied elapsed coordinate",
            timed["1"]["seconds"]==timed["3"]["seconds"]==10. and
            all(abs(timed["1"]["state"][k]-timed["3"]["state"][k])<1e-12 for k in ("H","V")))


def handoff_counterfactual(r):
    r.c.material("두 색의 관찰","두 색을 같은 밝기에서 관찰했더니 경계가 뚜렷했다.")
    r.step("색의 경계가 어떻게 보이는지 궁금해.","색을 관찰해서 판단하고 싶어.")
    variants={}
    for name,prior in (("boundary","색의 경계가 또렷해지는 이유를 확인하고 싶어."),
                       ("brightness","두 색의 밝기가 같은지를 확인하고 싶어.")):
        c=Chain(":memory:",policy=r.c.policy,answers={})
        try:
            r.c.db.backup(c.db)
            c.step(ScriptedAdapter([output("",prior)]))
            mat=r.object_id("material","두 색의 관찰")
            ref=re.search(r'(?m)^(r\d+): 자료 "두 색의 관찰" ',c.preview()[1]["content"]).group(1)
            actor=ScriptedAdapter([output(prior,"관찰 자료를 확인했어.",("read",ref))])
            result=c.step(actor)
            variants[name]={"input":actor.inputs[0],"receipt":result["receipts"][0],"next":c.preview()}
        finally:
            c.close()
    r.events.append({"kind":"handoff_counterfactual","variants":variants})
    a,b=variants.values()
    r.check("LC02","different exact prior rationale, same actual source/result, no future leakage",
            a["receipt"]["results"]==b["receipt"]["results"] and
            a["receipt"]["preceding_own_note"]!=b["receipt"]["preceding_own_note"] and
            all(v["receipt"]["preceding_own_note"] in v["input"][1]["content"]
                and "경계가 뚜렷했다" not in v["input"][1]["content"]
                and "경계가 뚜렷했다" in v["next"][1]["content"] for v in variants.values()))
    r.gap("LC02","causal rationale reconstruction","Both reasoning notes are authored; actual independent model response still NOT RUN.")


def wrong_direction(r):
    r.c.material("종이 관찰","접힌 자국의 방향은 종이의 색과 무관하다.")
    r.c.material("색 관찰","한쪽이 파란 종이와 흰 종이가 있다.")
    r.step("종이의 색이 접힌 자국 방향을 정할지도 모르겠네.","색을 보면 방향을 알 수 있는지 확인하고 싶어.",
           ("remember","종이 색 가설\n색이 접힌 자국의 방향을 정할지도 모른다."))
    r.step("먼저 색 관찰을 읽자.","색 자료를 읽었어.",("read",r.ref("색 관찰","자료")))
    r.step("색이 다른 건 알겠지만 자국의 방향은 설명하지 못했네.","색을 더 찾기보다 접힌 자국 자체를 확인하자.",
           ("read",r.ref("종이 관찰","자료")))
    e=r.step("방향과 색은 무관하다고 되어 있네. 내가 탐구할 대상을 잘못 잡았어.",
             "종이 색 가설은 이 관찰에서 지지되지 않아. 자국의 방향 자체를 비교하자.",
             ("search","종이 색 가설"))
    mem=next(x["ref"] for x in e["result"]["receipts"][0]["results"] if x["title"]=="종이 색 가설")
    r.step("이전 가설의 원문을 확인한 뒤 바꾸자.","기록 원문을 읽었어.",("read",mem))
    e=r.step("가설을 남겼던 이유는 지우지 않고 지금 판단만 고치자.",
             "색 가설을 수정하고, 방향 자체를 비교하는 쪽으로 생각을 바꿨어.",
             ("revise",mem+"\n종이 색 가설\n이전에는 색이 방향을 정한다고 추측했지만 접힌 자국 관찰에서는 무관하다는 설명을 확인했다."))
    obj=next(o for o in e["changed_objects"].values() if o["kind"]=="memory")
    r.check("LC04","actual wrong inquiry direction, revision retains original hypothesis",
            obj["version"]==2 and obj["versions"][0]["body"]=="색이 접힌 자국의 방향을 정할지도 모른다." and
            "무관하다는 설명" in obj["body"] and not r.c.tendency()["sources"])


def own_choice_recall(r):
    r.c.material("바람 장면","바람이 불었다. 나뭇잎이 흔들렸다.")
    r.c.material("물 장면","물이 흘렀다. 잔물결이 생겼다.")
    r.step("오늘은 무엇을 읽어볼까?","바람 장면을 먼저 읽고 싶어.")
    e=r.step("바람 쪽을 골랐어.","바람 장면을 실제로 읽었어.",("read",r.ref("바람 장면","자료")))
    choice=next(o for o in e["result"]["receipts"][0]["results"] if o["kind"]=="choice")
    r.step("다른 생각을 잠깐 해도 되겠지.","문장에서 동사가 하는 일을 생각해 보자.")
    e=r.step("아까는 왜 바람 쪽을 먼저 골랐지? 실제로 다른 선택도 있었는지 확인하고 싶어.",
             "내가 고른 실제 자료 기록을 찾아봤어.",("search","자료 선택"))
    ref=next(o["ref"] for o in e["result"]["receipts"][0]["results"] if o["kind"]=="choice")
    e=r.step("선택 기록 원문을 읽어보자.","당시 내 선택과 다른 선택지를 확인할 거야.",("read",ref))
    actual=e["result"]["receipts"][0]["results"][0]
    r.check("LC05,LC07","historical choice reread contains original available alternatives",
            actual["body"]==choice["body"] and actual["alternatives"]==choice["alternatives"] and
            "물 장면" in e["next_input"][1]["content"])
    r.step("물 장면도 있었는데 바람을 먼저 골랐구나. 한 번의 선택만으로 바람을 더 좋아한다고 말하긴 어렵겠다.",
           "선택은 확인했지만 아직 내 기호라고 단정하지 않을래.")
    r.check("LC05","no forced durable preference after self-inquiry",
            not any(o["kind"]=="self" for o in r.c.inspect()["objects"].values()))


def long_appraisal(r):
    r.c.material("관찰 원문","두 장면의 경계가 구분된다.")
    r.step("장면을 나누면 관계가 보이는지 확인하고 싶어.","장면 구분 방법")
    anchor=r.c.inspect()["frontier_id"]
    r.step("관찰을 읽어 보자.","장면 구분 방법을 시험했어.",("read",r.ref("관찰 원문","자료")))
    state=r.c.inspect()
    receipt=next(k for k,o in state["objects"].items() if o["kind"]=="action_result")
    material=r.object_id("material","관찰 원문")
    r.step("이 기록은 나중에 다시 비교할 수 있겠어.","다른 생각도 잠깐 해보자.")
    r.step("아까 무엇을 확인하려 했었지?","장면 구분 방법과 실행 기록을 찾아보자.",
           ("search","장면 구분 방법"),("search","실행 기록 @read"))
    # Only references visible in actual current prompt are used.
    p=r.c.preview()[1]["content"]
    s=r.c.inspect()
    refs=[s["aliases"][k] for k in (anchor,receipt,material)]
    r.check("LC14","historical target, outcome and observation refs actually offered",
            all(ref+":" in p for ref in refs))
    r.step("원래 생각과 실행 결과, 실제 관찰을 함께 다시 읽어 보자.",
           "옛 기록을 다시 확인했어.",("read"," ".join(refs)))
    r.step("관찰에서는 두 장면의 경계가 구분됐네. 이 사례에서 장면 구분 방법은 도움이 되었어.",
           "이번 사례에서 기존 방법은 유용했지만 모든 상황에서 그렇다고 단정하진 말자.")
    interpreted=r.c.inspect()["history"][-1]
    base=r.c.tendency()
    # Independent world rubric, not a semantic ML judge. Scores are controlled
    # fixture labels; proposal is derived from actual natural text spans.
    def review(bundle):
        correct=(bundle["target"]["body"]=="장면 구분 방법" and
                 bundle["evidence"][0]["body"]=="두 장면의 경계가 구분된다." and
                 bundle["q"]==.5 and bundle["proposal"] is not None and
                 "이 사례에서" in bundle["proposal"]["own_excerpt"])
        return {"verdict":"eligible" if correct else "unknown","reviewer":"controlled independent rubric",
                "reason":"국소 비교 근거가 제안과 일치" if correct else "충분한 근거가 없음"}
    def propose(bundle):
        return {"q":.5,"reason":"현재 관찰에 한해 기존 방법이 유용했다.",
                "own_excerpt":"이 사례에서 장면 구분 방법은 도움이 되었어.",
                "evidence_excerpt":"두 장면의 경계가 구분된다."}
    r.c.reviewer=review
    controls={}
    for name,proposer,judge in (
        ("supported",propose,review),
        ("wrong_sign",lambda b:propose(b)|{"q":-.5},review),
        ("excess_magnitude",lambda b:propose(b)|{"q":1.},review),
        ("invented_source",lambda b:propose(b)|{"evidence_excerpt":"두 장면은 항상 같다."},review),
        ("invented_thought",lambda b:propose(b)|{"own_excerpt":"내가 영원히 이 방법을 쓰겠다."},review),
        ("no_proposal",lambda b:None,review),
        ("no_reviewer",propose,None)):
        c=Chain(":memory:",policy=r.c.policy,answers={},reviewer=judge)
        try:
            r.c.db.backup(c.db)
            before=c.inspect()
            try:
                eid=c.assess_interpretation(anchor,1,receipt,interpreted,proposer=proposer)
                controls[name]={"admitted":True,"record":c.inspect()["objects"][eid],"state":c.tendency()}
            except ChainError as exc:
                controls[name]={"admitted":False,"error":str(exc),"unchanged":before==c.inspect(),"state":c.tendency()}
        finally:
            c.close()
    r.events.append({"kind":"long_appraisal_controls","controls":controls,"before":base})
    r.check("LC14","long-delayed natural interpretation proposal admitted only after full reread and independent review",
            controls["supported"]["admitted"] and controls["supported"]["state"]["H"]==base["H"]
            and controls["supported"]["state"]["V"]>0 and
            all(not v["admitted"] and v["unchanged"] for k,v in controls.items() if k!="supported"))
    r.gap("LC14","actual automatic semantic proposer and judge calibration",
          "Scripted proposal and world rubric are controlled fixtures, not measured model accuracy.")


CASES=(("continuity",continuity,DEFAULT),("preferences",preferences,DEFAULT),
       ("transfer",transfer,DEFAULT),("interruption",interruption,DEFAULT),
       ("syntax",syntax,DEFAULT),("tendency",tendency,
        Policy(commands=DEFAULT.commands,context_mode="conditioned",feedback_context=True,assessment_mode="trusted")),
       ("corrections",corrections,DEFAULT),("choice_counterfactual",choice_counterfactual,DEFAULT),
       ("competing_events",competing_events,DEFAULT),("recovery_pair",recovery_pair,DEFAULT),
       ("appraisal_boundary",appraisal_boundary,Policy(commands=DEFAULT.commands,context_mode="conditioned",assessment_mode="trusted")),
       ("clock_partition",clock_partition,Policy(commands=DEFAULT.commands,context_mode="conditioned",assessment_mode="trusted")),
       ("handoff_counterfactual",handoff_counterfactual,DEFAULT),("wrong_direction",wrong_direction,DEFAULT),
       ("own_choice_recall",own_choice_recall,DEFAULT),
       ("long_appraisal",long_appraisal,Policy(commands=DEFAULT.commands,context_mode="conditioned")))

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
