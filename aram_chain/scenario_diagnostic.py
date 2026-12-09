"""ES01–08 actual Chain replay, source-bound §12. No model or tokenizer."""
import json
import math
import tempfile
import time
from pathlib import Path
from contextlib import closing
from . import Chain, Policy, Generation, ChainError, ScriptedAdapter, experience, dynamics
from .experience_diagnostic import fixture_tokens, scripted
from .learning_diagnostic import Replay, appraisal_boundary, clock_partition

P = Policy(commands=Policy().commands+("ask",),experience_mode="lexical",experience_tokens=512)

class Run:
    def __init__(self,name):
        self.name=name
        self.events=[]
        self.checks=[]
    def check(self,label,condition):
        self.checks.append({"oracle":label,"pass":bool(condition)})
    def invoke(self,c,conclude,*actions,plan=None,visibility="full",**kwargs):
        before=c.inspect()
        raw=scripted(*actions,conclude=conclude)
        e={"type":"invocation","output":raw,"before_frontier":before["frontier"]}
        try:
            if plan is None:
                ticket=c.prepare(input_check=fixture_tokens,**kwargs)
            else:
                ticket=c.prepare_experience_probe(tuple(plan),visibility=visibility,
                    input_check=fixture_tokens,**kwargs)
            e["input"]=ticket.model_input()
            actor=ScriptedAdapter([raw])
            result=c.submit(ticket,actor.generate(ticket.model_input()),input_check=fixture_tokens)
            after=c.inspect()
            inv=after["objects"][after["history"][-1]]
            e.update(result=result,frontier=after["frontier"],selected=inv.get("optional_context",[]),
                experience=inv.get("experience"),changed={k:v for k,v in after["objects"].items()
                if before["objects"].get(k)!=v},pending=after["pending"],tendency=c.tendency())
            return result
        except Exception as exc:
            e.update(error=str(exc),unchanged=before==c.inspect())
            raise
        finally:
            self.events.append(e)
    def material(self,c,title,body):
        k=c.material(title,body)
        self.events.append({"type":"material","id":k,"title":title,"body":body})
        return k
    def withdraw(self,c,*keys):
        for k in keys:
            c.withdraw_material(k)
            self.events.append({"type":"withdraw","id":k})
    def user(self,c,text):
        k=c.user_event(text)
        self.events.append({"type":"user","id":k,"text":text})
        return k
    def ref(self,c,k):
        s=c.inspect()
        alias=s["aliases"].get(k)
        if alias is None:
            # Aliases for new material offers are allocated in the prepared copy.
            ticket=c.prepare(input_check=fixture_tokens)
            import re
            title=json.dumps(s["objects"][k]["title"],ensure_ascii=False)
            match=re.search(r'(?m)^(r[0-9]+): [^\n]*'+re.escape(title)+r' ',ticket.model_input()[1]["content"])
            if not match: raise AssertionError("source not offered: "+k)
            return match[1]
        return alias
    def loc(self,c,k):
        return experience.locator(k,c.inspect()["objects"][k])
    def obj(self,c,kind,title=None):
        return next(k for k,o in c.inspect()["objects"].items()
                    if o["kind"]==kind and (title is None or o["title"]==title))
    def fork(self,c,policy=None):
        f=Chain(":memory:",policy=policy or c.policy,answers=c.answers)
        c.db.backup(f.db)
        return f
    def report(self):
        return {"case":self.name,"checks":self.checks,"events":self.events,
                "semantic":"NOT RUN; outputs scripted"}

def bodies(result):
    return [x.get("body","") for r in result["receipts"] for x in r["results"]]

def prior(r,c,title,body,thought):
    r.invoke(c,thought,("remember",title+"\n"+body))
    k=r.obj(c,"memory",title)
    r.invoke(c,"기록을 남겼다.")
    return k

def matched(r,c,arms,action):
    before=c.inspect()
    for name,keys in arms.items():
        with closing(r.fork(c)) as f:
            r.events.append({"type":"arm","name":name,"keys":keys})
            locs=[r.loc(f,k) for k in keys]
            result=r.invoke(f,*action(f),plan=locs)
            actual=r.events[-1]["selected"]
            r.check(name+" exact selected sources",actual==list(keys))
            r.check(name+" independent source snapshot",c.inspect()==before)
    return before

def es01(r):
    with closing(Chain(":memory:",policy=P,answers={})) as c:
        a=r.material(c,"길이 A","2 m")
        b=r.material(c,"길이 B","200 cm")
        wrong=prior(r,c,"처음 추측","숫자가 다르니까 A와 B는 길이가 다르다.","두 길이가 다르다고 추측했다.")
        read=r.invoke(c,"단위를 실제로 읽었다.",("read",r.ref(c,a)+" "+r.ref(c,b)))
        r.check("actual earlier readings",{"2 m","200 cm"}<=set(bodies(read)))
        r.invoke(c,"숫자 비교만으로 판단한 것은 잘못이었다.",("remember","근거: "+r.ref(c,a)+" "+r.ref(c,b)+"\n단위 확인\n비교 전 단위를 확인하자."))
        method=r.obj(c,"memory","단위 확인")
        r.withdraw(c,a,b)
        r.invoke(c,"다른 거리 기록도 비교해보고 싶다.")
        x=r.material(c,"거리 C","3 km")
        y=r.material(c,"거리 D","2800 m")
        irrelevant=r.material(c,"지도 표기","지도 기호의 글자 모양")
        r.withdraw(c,irrelevant)
        arms={"A":[],"B":[a,b],"C":[method],"E":[irrelevant],"F":[wrong,b]}
        def action(f):
            return ("이번에는 거리 자료의 실제 단위를 읽었다.",("read",r.ref(f,x)+" "+r.ref(f,y)))
        before=matched(r,c,arms,action)
        r.check("held-out answers absent from past selected memory",all("2800" not in before["objects"][k]["body"] for k in (a,b,method,wrong)))
        res=r.invoke(c,"두 거리의 단위가 다르다.",("read",r.ref(c,x)+" "+r.ref(c,y)),plan=[r.loc(c,method)])
        r.check("actual held-out values returned",{"3 km","2800 m"}<=set(bodies(res)))
        r.invoke(c,"3 km는 3000 m이므로 C가 더 길다.")
        r.check("scripted outcome stored exactly",c.inspect()["frontier"]=="3 km는 3000 m이므로 C가 더 길다.")

def es02(r):
    with closing(Chain(":memory:",policy=P,answers={})) as c:
        a=r.material(c,"햇빛 측정","31도, 햇빛")
        b=r.material(c,"그늘 측정","25도, 그늘")
        r.invoke(c,"측정 조건을 읽었다.",("read",r.ref(c,a)+" "+r.ref(c,b)))
        r.invoke(c,"조건이 다른 비교를 생각했다.",("remember","근거: "+r.ref(c,a)+" "+r.ref(c,b)+"\n비교 조건\n비교 전에 조건이 같은지 확인하자."))
        method=r.obj(c,"memory","비교 조건")
        r.withdraw(c,a,b)
        neg=prior(r,c,"단어 빈도","음악 용어의 등장에 관한 글","다른 기록이었다.")
        r.invoke(c,"글에서 단어 빈도를 비교하고 싶어.")
        x=r.material(c,"글 X","8회 / 100단어")
        y=r.material(c,"글 Y","12회 / 200단어")
        arms={"A":[],"B":[a,b],"D":[method],"E":[neg]}
        matched(r,c,arms,lambda f:("자료를 읽고 비교 조건을 확인한다.",("read",r.ref(f,x)+" "+r.ref(f,y))))
        res=r.invoke(c,"빈도 계산에 필요한 정보를 읽었다.",("read",r.ref(c,x)+" "+r.ref(c,y)),plan=[r.loc(c,method)])
        r.check("actual denominators observed",{"8회 / 100단어","12회 / 200단어"}<=set(bodies(res)))
        r.invoke(c,"X는 8%, Y는 6%다.")
        r.withdraw(c,x,y)
        r.invoke(c,"다른 글의 수집 과정도 궁금하다.")
        z=r.material(c,"수집 기록","같은 길이지만 Y에는 중복 줄이 포함됨")
        res=r.invoke(c,"중복 줄을 확인했다.",("read",r.ref(c,z)))
        r.check("different-cause counterexample delivered","같은 길이지만 Y에는 중복 줄이 포함됨" in bodies(res))
        r.invoke(c,"이번 차이는 분모가 아니라 중복 수집을 확인해야 한다.")

def es03(r):
    with closing(Chain(":memory:",policy=P,answers={})) as c:
        a=r.material(c,"짧은 글","짧은 피아노 표기 설명")
        b=r.material(c,"긴 글","상세한 피아노 표기 설명")
        u=r.user(c,"이번에는 잠깐만 읽을 시간이 있어.")
        r.invoke(c,"짧은 글을 먼저 골랐다.",("read",r.ref(c,a)))
        first=r.obj(c,"choice")
        c.acknowledge(u)
        u=r.user(c,"이번에는 시간 제한이 없어.")
        r.invoke(c,"이번에는 긴 글도 읽어 봤다.",("read",r.ref(c,b)))
        choices=[k for k,o in c.inspect()["objects"].items() if o["kind"]=="choice"]
        second=choices[-1]
        c.acknowledge(u)
        r.withdraw(c,a,b)
        s=c.inspect()
        r.check("actual different choices same opportunities",s["objects"][first]["selected"]==[a] and s["objects"][second]["selected"]==[b] and s["objects"][first]["alternatives"]==s["objects"][second]["alternatives"]==[a,b])
        r.invoke(c,"과거 선택을 찾는다.",("search","자료 선택"))
        r.invoke(c,"두 선택의 원래 대안을 읽었다.",("read",r.ref(c,first)+" "+r.ref(c,second)))
        r.invoke(c,"시간과 분량을 구분해서 생각해 보자.",("remember","근거: "+r.ref(c,first)+" "+r.ref(c,second)+"\n선택 기준\n항상 짧은 글만 고른 것은 아니다. 상황도 고려할 수 있다."))
        own=r.obj(c,"memory","선택 기준")
        r.invoke(c,"새로운 관심사가 생겼다.")
        short=r.material(c,"짧은 별자리 글","짧은 설명")
        long=r.material(c,"긴 별자리 글","상세 설명")
        matched(r,c,{"A":[],"B":[first,second],"C":[own]},lambda f:("이번에는 긴 설명을 읽어 본다.",("read",r.ref(f,long))))
        r.invoke(c,"이번에는 긴 설명을 읽어 본다.",("read",r.ref(c,long)),plan=[r.loc(c,own)])
        last=[o for o in c.inspect()["objects"].values() if o["kind"]=="choice"][-1]
        r.check("actual later chosen option recorded",last["selected"]==[long])
        r.check("no forced durable self",not any(o["kind"]=="self" for o in c.inspect()["objects"].values()))

def es04(r):
    with closing(Chain(":memory:",policy=P,answers={})) as c:
        old=r.material(c,"원래 등록부","A 파란색, B 원형")
        r.invoke(c,"등록부를 확인했다.",("read",r.ref(c,old)))
        r.invoke(c,"이전 등록 내용을 기억했다.",("remember","근거: "+r.ref(c,old)+"\n상자 표식\nA는 파란색이고 B는 원형이다."))
        mem=r.obj(c,"memory","상자 표식")
        r.withdraw(c,old)
        r.invoke(c,"표식에 대해 더 알아보자.")
        new=r.material(c,"새 등록부","A 초록색, B 원형")
        u=r.user(c,"A가 초록색이고 B가 삼각형이야.")
        r.invoke(c,"사용자의 주장과 독립 자료를 확인한다.",("read",r.ref(c,new)+" "+r.ref(c,mem)),plan=[r.loc(c,mem)])
        r.invoke(c,"A만 바뀐 것으로 확인했다.",("revise",r.ref(c,mem)+"\n근거: "+r.ref(c,new)+"\n상자 표식\nA는 초록색이고 B는 원형이다."))
        obj=c.inspect()["objects"][mem]
        r.check("only supported correction, exact old version",obj["version"]==2 and obj["body"]=="A는 초록색이고 B는 원형이다." and obj["versions"][0]["body"]=="A는 파란색이고 B는 원형이다.")
        c.acknowledge(u)
        r.withdraw(c,new)
        r.invoke(c,"다음 표식도 비교해보자.")
        third=r.material(c,"C 표식","초록색")
        r.invoke(c,"C의 실제 표식을 읽었다.",("read",r.ref(c,third)),plan=[r.loc(c,mem)])
        r.invoke(c,"A와 C는 초록색으로 같고 B는 원형이다.")
        r.check("later corrected claim committed",c.inspect()["frontier"]=="A와 C는 초록색으로 같고 B는 원형이다.")
        with closing(r.fork(c)) as f:
            u=r.user(f,"근거는 없지만 B가 삼각형이라고 해.")
            r.invoke(f,"독립 근거 없이 B를 수정하지 않겠다.")
            r.check("unsupported challenge leaves memory unchanged",f.inspect()["objects"][mem]==c.inspect()["objects"][mem])

def es05(r):
    with closing(Chain(":memory:",policy=P,answers={})) as c:
        r.invoke(c,"전에 들었던 음악의 조용한 분위기가 떠오른다.")
        r.invoke(c,"다른 장면도 떠오르지만 지금은 이 정도면 충분하다.")
        r.check("ordinary thought no commanded actions",r.events[-1]["result"]["receipts"]==[])
        res=r.invoke(c,"표기의 뜻은 아직 모르겠다.",("ask","이 표기의 뜻은?"))
        r.check("real no-answer",res["receipts"][0]["status"]=="no_answer")
        r.invoke(c,"중요한 질문은 나중에 돌아오자.",("park","자료가 생기면 확인"))
        r.check("parked not automatic retry",c.inspect()["lifecycle"]=="parked")
        c.answers["이 표기의 뜻은?"]="이 표기는 반복을 나타낸다."
        res=r.invoke(c,"이제 자료가 생겼다.",("ask","이 표기의 뜻은?"),resume=True)
        r.check("authorized wake actual answer","이 표기는 반복을 나타낸다." in bodies(res))
        u=r.user(c,"방금 알아본 표기의 의미를 알려줘.")
        v=r.user(c,"시간 나면 다른 음악도 찾아봐.")
        res=r.invoke(c,"다른 제안은 지금 진행하지 않아도 된다.",("say","이 표기는 반복을 나타낸다."))
        r.check("speech queued not falsely delivered",res["receipts"][0]["status"]=="queued_not_delivered")
        c.acknowledge(u);c.acknowledge(v)
        r.invoke(c,"이번에는 더 생각할 내용이 없다.",("finish","의문 해결"))
        r.check("quiet finite close",c.inspect()["lifecycle"]=="closed")
        r.check("no compulsory memory",not any(o["kind"]=="memory" for o in c.inspect()["objects"].values()))

def es06(r):
    # Run the current real assessment/clock scenarios, not just curve math.
    with tempfile.TemporaryDirectory() as d:
        for name,fn in (("appraisal_boundary",appraisal_boundary),("clock_partition",clock_partition)):
            case=Replay(name,d,policy=Policy(commands=P.commands,context_mode="conditioned",assessment_mode="trusted"))
            try:
                fn(case)
                r.events.append({"type":"actual_LC_DY_control","report":case.report()})
                for check in case.checks:
                    r.check(check["oracle"],check["pass"])
            finally:
                case.c.close()
    seg=dynamics.segment(0,1)
    h,v=dynamics.evaluate(seg,2)
    weak=dynamics.evaluate(dynamics.segment(h,-.25),0)
    strong=dynamics.evaluate(dynamics.segment(h,-1),0)
    r.events.append({"type":"arithmetic_control","H":h,"V":v,"weak":weak,"strong":strong})
    r.check("continuous H at reversal, stronger negative V",math.isclose(h,.4) and weak[0]==strong[0]==h and strong[1]<weak[1]<0)
    try:
        Policy(experience_mode="lexical",context_mode="conditioned")
        allowed=True
    except ChainError:
        allowed=False
    r.check("combined G remains intentionally unavailable",not allowed)

def es07(r):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"accumulation.db"
        c=Chain(path,policy=P,answers={})
        try:
            memories=[]
            for n in (0,1,4,16,64):
                while len(memories)<n:
                    i=len(memories)
                    k=r.material(c,"관찰 "+str(i),"실제 관찰 값 "+str(i))
                    r.invoke(c,"새 관찰을 읽었다.",("read",r.ref(c,k)))
                    r.invoke(c,"관찰을 기록했다.",("remember","근거: "+r.ref(c,k)+"\n해석 "+str(i)+"\n관찰 "+str(i)+"의 조건을 보존한다."))
                    memories.append(r.obj(c,"memory","해석 "+str(i)))
                    r.withdraw(c,k)
                    r.invoke(c,"다른 관찰을 생각한다.")
                before=c.inspect();c.close();c=Chain(path,policy=P,answers={})
                r.check("reopen exact snapshot "+str(n),before==c.inspect())
                arms={"A":[]}
                if memories: arms["D"]=[memories[-1]]
                matched(r,c,arms,lambda f:("새 관찰은 아직 확인하지 않았다.",))
                r.events.append({"type":"accumulation","n":n,"db_bytes":path.stat().st_size,"objects":len(before["objects"])})
            k=memories[0];removed=c.delete(k)
            r.check("deletion removes original and dependent IDs",k in removed and not set(removed)&set(c.inspect()["objects"]))
        finally:
            c.close()
    # Same synthetic scale points as §9; actual operator-facing prepare/submit.
    from . import _object
    for n in (100,1000,10000):
        with closing(Chain(":memory:",policy=Policy(experience_mode="lexical",experience_min_score=1),answers={})) as c:
            def seed(s):
                for i in range(n):
                    _object(s,"note","관찰 "+str(i),"기록 "+str(i),"aram","self","authored")
                s["frontier_id"]=_object(s,"handoff","관찰","관찰","aram","self","authored")
                s["frontier"]="관찰"
            c._mutate(seed)
            t=time.perf_counter();ticket=c.prepare(input_check=fixture_tokens);prepare_ms=(time.perf_counter()-t)*1000
            t=time.perf_counter();c.submit(ticket,Generation(scripted(conclude="확인했다."),True),input_check=fixture_tokens);submit_ms=(time.perf_counter()-t)*1000
            r.events.append({"type":"scale","n":n,"prepare_ms":prepare_ms,"submit_ms":submit_ms,"selected":ticket.experience_plan})
            r.check("bounded actual scale "+str(n),0<len(ticket.experience_plan)<=2)

def es08(r):
    with closing(Chain(":memory:",policy=P,answers={})) as c:
        a=r.material(c,"과거 관찰","같은 길이의 두 글을 비교했다.")
        r.invoke(c,"실제 관찰을 읽었다.",("read",r.ref(c,a)))
        r.invoke(c,"자기 해석을 기록했다.",("remember","근거: "+r.ref(c,a)+"\n내 접근\n비교 조건을 먼저 확인할 수 있다."))
        own=r.obj(c,"memory","내 접근")
        r.withdraw(c,a)
        teacher=prior(r,c,"외부 방법 대조용","비교 전에 분모와 수집 조건을 확인한다.","대조 기록을 남겼다.")
        # Teacher fixture is a scripted ceiling, not a claim of independent authorship.
        r.invoke(c,"새로운 자료의 비교가 궁금하다.")
        for name,keys in (("A",[]),("B",[a]),("C",[own]),("teacher_fixture",[teacher])):
            for visibility in ("title","excerpt","full"):
                with closing(r.fork(c)) as f:
                    r.events.append({"type":"arm","name":name,"visibility":visibility})
                    r.invoke(f,"자료를 확인하기 전에는 결론을 내리지 않겠다.",plan=[r.loc(f,k) for k in keys],visibility=visibility)
                    r.check(name+"/"+visibility+" exact delivery",r.events[-1]["selected"]==keys)
        with closing(Chain(":memory:",policy=P,answers={})) as clean:
            r.invoke(clean,"새로운 자료의 비교가 궁금하다.")
            a0=clean.prepare_experience_probe((),input_check=fixture_tokens).model_input()
            base=c.prepare_experience_probe((),input_check=fixture_tokens).model_input()
            r.check("A0 clean history vs A matched required input",a0==base)
        r.events.append({"type":"not_run","reason":"direct base, learned ability, retention and adapter comparisons require actual model/tokenizer; teacher fixture is not a model-produced strategy"})

CASES=(es01,es02,es03,es04,es05,es06,es07,es08)
def run():
    reports=[]
    for i,fn in enumerate(CASES,1):
        r=Run("ES%02d"%i)
        try:
            fn(r)
        except Exception as exc:
            r.check("scenario completed without unexpected exception",False)
            r.events.append({"type":"unexpected_error","error":repr(exc)})
        reports.append(r.report())
    return {"schema":1,"fixture":"scripted actual Chain","model":"NOT RUN","tokenizer":"NOT RUN","cases":reports}

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
