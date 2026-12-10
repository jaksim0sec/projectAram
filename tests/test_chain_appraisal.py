"""CHAIN-002 structural checks; scripted scorers are not model-quality evidence."""
import contextlib
import json
import math
import sqlite3
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from aram_chain import Chain, ChainError, Generation, Policy, ScriptedAdapter
from aram_chain import appraisal, dynamics, experience, _norm, _grams, _object
from aram_chain.model import LocalTransformersAdapter


def out(*actions,note="",conclude="표현 구분을 더 살펴보자."):
    return (note+"\n" if note else "")+"".join("@"+a+"\n"+v+"\n\n" for a,v in actions)+"@conclude\n"+conclude


def tokens(messages):
    return [0]*max(1,(sum(len(m["content"]) for m in messages)+3)//4)


def policy(mode="conditioned",assessment="model-scored",**kw):
    return Policy(experience_mode="combined",context_mode=mode,assessment_mode=assessment,
                  experience_min_score=1,**kw)


IDENTITY={"fixture":"not actual Kanana"}


def calibration():
    return {"schema":appraisal.SCHEMA,"prompt_hash":appraisal.PROMPT_HASH,
            "status":"sealed_pass","identity":IDENTITY,"thresholds":{"m":.35,"u":.35,"d":.20},
            "calibration_hash":"a"*64,"sealed_hash":"b"*64,"retrieval_hash":"c"*64,"retrieval_min_score":1,
            "calibration_metrics":{"pass":True,"signed_gold":30,"accepted":24,"signed_accepted":24,
                                   "wrong":0,"inversions":0,"missing_admissions":0},
            "sealed_metrics":{"pass":True,"signed_gold":70,"accepted":56,"signed_accepted":56,
                              "wrong":0,"inversions":0,"missing_admissions":0}}


class FixtureAdapter:
    appraisal_identity=IDENTITY
    def __init__(self,outputs=(),label="support",hook=None):
        self.outputs=iter(outputs)
        self.label=label
        self.hook=hook
        self.calls=[]
        self.inputs=[]
    def encode(self,messages):
        return tokens(messages)
    def generate(self,messages):
        self.inputs.append(messages)
        return Generation(next(self.outputs),True)
    def label_plan(self,messages,labels,*,allow_multi=False):
        return {"prefix":[0],"continuations":{k:[i+1] for i,k in enumerate(labels)}}
    def score_labels(self,messages,labels,*,deadline,plan=None):
        self.calls.append(messages)
        if self.hook:
            self.hook()
        choices=json.loads(messages[1]["content"])["choices"]
        target=appraisal.KOREAN[appraisal.LABELS.index(self.label)]
        return {"log_probs":{k:(0. if choices[k]==target else -4.) for k in labels},
                "forward_count":1,"input_tokens":1,"method":"fixture","token_ids":[0],
                "continuations":plan["continuations"],"wall_seconds":0.}


# A small pure-Python tensor/model substitute exercises the real adapter
# forward-only branch without introducing PyTorch as a core CI dependency.
class Tensor:
    def __init__(self,data):
        self.data=data
    @property
    def shape(self):
        dims=[]
        v=self.data
        while isinstance(v,list):
            dims.append(len(v))
            v=v[0] if v else None
        return tuple(dims)
    @property
    def ndim(self):
        return len(self.shape)
    def __getitem__(self,index):
        def take(v,idx):
            if not idx:
                return v
            head,*tail=idx
            if isinstance(head,slice):
                return [take(x,tail) for x in v[head]]
            return take(v[head],tail)
        return Tensor(take(self.data,list(index) if isinstance(index,tuple) else [index]))
    def float(self):
        return self
    def item(self):
        return self.data
    def all(self):
        def flat(v):
            return all(flat(x) for x in v) if isinstance(v,list) else bool(v)
        return Tensor(flat(self.data))


def fake_torch():
    def recursive(v,fn):
        return [recursive(x,fn) for x in v] if isinstance(v,list) else fn(v)
    def log_softmax(t,dim):
        assert dim==-1
        return Tensor([[x-max(row)-math.log(sum(math.exp(y-max(row)) for y in row))
                        for x in row] for row in t.data])
    return types.SimpleNamespace(tensor=lambda data,device=None:Tensor(data),
          ones_like=lambda t:Tensor(recursive(t.data,lambda _:1)),
          inference_mode=contextlib.nullcontext,isfinite=lambda t:Tensor(recursive(t.data,math.isfinite)),
          log_softmax=log_softmax)


class FakeTokenizer:
    all_special_ids=[7]
    all_special_tokens=[]
    eos_token_id=7
    def __init__(self,multi=False):
        self.seqs={s:([i+1,(i+1)%4+1] if multi else [i+1]) for i,s in enumerate("ABCD")}
    def apply_chat_template(self,messages,*,tokenize,**kw):
        return [0] if tokenize else "P"
    def encode(self,text,add_special_tokens=False):
        return [0]+(self.seqs[text[1:]] if len(text)>1 else [])
    def decode(self,ids,**kw):
        if ids==[0]:
            return "P"
        return next("P"+k for k,v in self.seqs.items() if ids==[0]+v)


class FakeModel:
    config=types.SimpleNamespace(max_position_embeddings=8192)
    generation_config=types.SimpleNamespace(eos_token_id=7)
    def __init__(self,nonfinite=False):
        self.calls=[]
        self.nonfinite=nonfinite
    def eval(self):
        pass
    def get_input_embeddings(self):
        return types.SimpleNamespace(weight=types.SimpleNamespace(device=types.SimpleNamespace(type="cpu")))
    def forward(self,input_ids,attention_mask,use_cache,logits_to_keep=0):
        assert not use_cache
        self.calls.append(input_ids.data)
        row=[float(i) for i in range(8)]
        if self.nonfinite:
            row[1]=float("nan")
        return types.SimpleNamespace(logits=Tensor([[list(row) for _ in range(logits_to_keep)]]))
    __call__=forward
    def generate(self,*a,**kw):
        raise AssertionError("scoring must never call generate")


class ScoreTests(unittest.TestCase):
    def test_label_prefix_and_scoring(self):
        messages=[{"role":"system","content":"eval"},{"role":"user","content":"example"}]
        for multi in (False,True):
            model=FakeModel()
            tokenizer=FakeTokenizer(multi)
            adapter=LocalTransformersAdapter(model,tokenizer)
            if multi:
                with self.assertRaises(ChainError):
                    adapter.label_plan(messages,tuple("ABCD"))
            plan=adapter.label_plan(messages,tuple("ABCD"),allow_multi=multi)
            with patch.dict(sys.modules,{"torch":fake_torch()}):
                scores=adapter.score_labels(messages,tuple("ABCD"),plan=plan,deadline=time.monotonic()+10)
            z=math.log(sum(math.exp(i) for i in range(8)))
            for k,seq in tokenizer.seqs.items():
                self.assertAlmostEqual(scores["log_probs"][k],sum(i-z for i in seq),places=6)
            self.assertEqual(len(model.calls),4 if multi else 1)
            self.assertEqual(scores["forward_count"],len(model.calls))
            self.assertEqual(plan["prefix"],[0])
    def test_permutation_and_finite(self):
        fake=FixtureAdapter()
        scored=appraisal.score(fake,{"target":"검증"},time.monotonic()+10,calibration()["thresholds"])
        self.assertGreater(scored["q"],.8)
        self.assertEqual(len(fake.calls),2)
        self.assertEqual(scored["permutations"][0]["mapping"]["support"],"A")
        self.assertEqual(scored["permutations"][1]["mapping"]["support"],"D")
        self.assertAlmostEqual(scored["tv"],0)
        self.assertIsNone(appraisal.decide([[.8,.1,.05,.05],[.1,.8,.05,.05]],calibration()["thresholds"])["q"])
        self.assertIsNone(appraisal.decide([[.5,.5,0.,0.]]*2,calibration()["thresholds"])["q"])
        with self.assertRaises(ValueError):
            appraisal.distribution([0.,1.,2.,float("inf")])
        model=FakeModel(nonfinite=True)
        adapter=LocalTransformersAdapter(model,FakeTokenizer())
        with patch.dict(sys.modules,{"torch":fake_torch()}):
            with self.assertRaisesRegex(ChainError,"nonfinite"):
                adapter.score_labels(fake.calls[0],tuple("ABCD"),deadline=time.monotonic()+10)
    def test_budget_and_no_generate(self):
        messages=[{"role":"user","content":"source"}]
        adapter=LocalTransformersAdapter(FakeModel(),FakeTokenizer(),max_input_tokens=1)
        with self.assertRaisesRegex(ChainError,"budget"):
            adapter.label_plan(messages,tuple("ABCD"))
        adapter=LocalTransformersAdapter(FakeModel(),FakeTokenizer())
        with patch.dict(sys.modules,{"torch":fake_torch()}):
            with self.assertRaisesRegex(ChainError,"deadline"):
                adapter.score_labels(messages,tuple("ABCD"),deadline=time.monotonic()-1)
        self.assertEqual(adapter.model.calls,[])


class RuntimeAppraisalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"chain.sqlite"
        self.c=Chain(self.path,policy=policy(),calibration=calibration())
        self.addCleanup(lambda:self.c.close())
    def objects(self,kind):
        return [(k,o) for k,o in self.c.inspect()["objects"].items() if o["kind"]==kind]
    def setup_history(self,*,label="support",hook=None,second=False):
        first=self.c.material("표현 구분 자료","두 표현은 문맥이 달라 구분하면 의미가 선명해진다.")
        if second:
            extra=self.c.material("다른 표현 자료","이것은 다른 관찰이다.")
        adapter=FixtureAdapter([out(conclude="표현 구분 방법을 확인해 보자.")],label=label,hook=hook)
        self.c.step(adapter)
        self.assertEqual(len(adapter.calls),0)
        state=self.c.inspect()
        target=state["frontier_id"]
        ref=state["aliases"][first]
        actions=[("read",ref)]
        if second:
            actions.append(("read",state["aliases"][extra]))
        adapter.outputs=iter([out(*actions,note="이 자료를 보자.",conclude="표현 구분 결과를 해석하자.")])
        self.c.step(adapter)
        self.assertEqual(len(adapter.calls),0)
        adapter.outputs=iter([out(note="문맥을 구분하는 방식이 이 사례에 도움이 된다.",
                                  conclude="표현 구분 방법을 더 생각해 보자.")])
        return first,target,adapter
    def test_eligible_auto_appraisal(self):
        material,target,adapter=self.setup_history()
        self.c.step(adapter,request_id="interpret")
        events=self.objects("context_assessment")
        self.assertEqual(len(events),1)
        _,event=events[0]
        self.assertEqual(event["target"],target)
        self.assertEqual(event["evidence"],[material])
        self.assertEqual(event["admission"],appraisal.SCHEMA)
        self.assertIsNone(event["review"])
        self.assertEqual(len(adapter.calls),2)
        q=(1-math.exp(-4))/(1+3*math.exp(-4))
        self.assertAlmostEqual(event["q"],q,places=9)
        self.assertEqual(self.c.tendency()["H"],0.)
        self.assertGreater(self.c.tendency()["V"],0.)
        adapter.outputs=iter([out(conclude="다른 표현 구분 방법을 살펴보자.")])
        self.c.step(adapter)
        expected,_=dynamics.evaluate(dynamics.segment(0.,q),1.)
        self.assertAlmostEqual(self.c.tendency()["H"],expected,places=9)
        self.assertEqual(len(adapter.calls),2)
    def test_no_call_ineligible(self):
        _,_,adapter=self.setup_history(second=True)
        self.c.step(adapter)
        self.assertEqual(adapter.calls,[])
        self.assertEqual(self.objects("appraisal_attempt"),[])
        self.c.reset()
        self.c.calibration=None
        _,_,adapter=self.setup_history()
        self.c.step(adapter)
        self.assertEqual(adapter.calls,[])
        self.assertEqual(self.objects("context_assessment"),[])
    def test_subjective_objective_boundary(self):
        # Scope and data separation are structural; semantic performance needs
        # independent real-model labels. Mixed/insufficient never yield an impulse.
        for label in ("mixed","insufficient","contradict"):
            self.c.reset()
            _,_,adapter=self.setup_history(label=label)
            self.c.step(adapter)
            self.assertEqual(len(adapter.calls),2)
            attempt=self.objects("appraisal_attempt")[0][1]
            payload=json.loads(adapter.calls[0][1]["content"])
            self.assertEqual(payload["kind_hint"],"contextual")
            self.assertIn("decision_messages",payload)
            self.assertIn("later_own_text",payload)
            self.assertIn("주관적 선호",adapter.calls[0][0]["content"])
            if label=="contradict":
                self.assertEqual(attempt["status"],"admitted")
                self.assertLess(self.c.tendency()["V"],0.)
            else:
                self.assertEqual(attempt["status"],"abstained")
                self.assertEqual(self.objects("context_assessment"),[])
    def test_duplicate_stale_atomic(self):
        _,_,adapter=self.setup_history()
        first=self.c.step(adapter,request_id="same")
        self.assertEqual(self.c.step(adapter,request_id="same"),first)
        self.assertEqual(len(adapter.calls),2)
        self.assertEqual(len(self.objects("context_assessment")),1)
        appraisal.after_commit(self.c,adapter,time.monotonic()+10)
        self.assertEqual(len(adapter.calls),2)
        self.c.reset()
        _,_,adapter=self.setup_history(hook=lambda:self.c.user_event("새로운 외부 정보"))
        self.c.step(adapter)
        self.assertEqual(self.objects("appraisal_attempt")[0][1]["status"],"stale")
        self.assertEqual(self.objects("context_assessment"),[])
        self.assertIn("새로운 외부 정보",self.c.preview()[1]["content"])
    def test_interrupt_resume_delete(self):
        material,_,adapter=self.setup_history()
        def interrupted():
            raise KeyboardInterrupt
        adapter.hook=interrupted
        with self.assertRaises(KeyboardInterrupt):
            self.c.step(adapter,request_id="interrupted")
        self.assertEqual(self.objects("appraisal_attempt")[0][1]["status"],"started")
        self.c.close()
        self.c=Chain(self.path,policy=policy(),calibration=calibration())
        self.assertEqual(self.objects("appraisal_attempt")[0][1]["status"],"interrupted")
        before=len(adapter.calls)
        self.c.step(adapter,request_id="interrupted")
        self.assertEqual(len(adapter.calls),before)
        self.c.delete(material)
        self.assertEqual(self.objects("appraisal_attempt"),[])
        self.assertEqual(self.objects("context_assessment"),[])
    def test_snapshot_exact_and_privilege(self):
        material,target,adapter=self.setup_history()
        self.c.step(adapter)
        gen=self.objects("generation")
        snapshot=gen[1][1]["snapshot_v1"]
        self.assertEqual(snapshot["messages"],adapter.inputs[1])
        self.assertEqual(snapshot["digest"],experience.digest(adapter.inputs[1]))
        self.assertEqual(snapshot["frontier"][0],target)
        self.assertIn(material,gen[1][1]["parents"])
        self.assertNotIn("@judge",adapter.inputs[1][0]["content"])
        with self.assertRaises(ChainError):
            self.c.record_assessment(target,1,self.objects("action_result")[0][0],.8,"manual q")
        self.assertEqual(len(self.objects("context_assessment")),1)
        self.c.delete(material)
        self.assertEqual(self.objects("context_assessment"),[])
        self.assertEqual(self.c.tendency()["H"],0.)
    def test_user_event_during_scoring(self):
        self.test_duplicate_stale_atomic()
        self.c.reset()
        _,_,adapter=self.setup_history(hook=self.c.stop)
        self.c.step(adapter)
        self.assertEqual(self.objects("context_assessment"),[])
        self.assertEqual(self.objects("appraisal_attempt")[0][1]["status"],"stale")
    def test_legacy_off_parity(self):
        legacy=Chain(":memory:")
        self.addCleanup(legacy.close)
        adapter=FixtureAdapter([out(conclude="점수 없는 자연스러운 사고")])
        legacy.step(adapter)
        self.assertEqual(adapter.calls,[])
        state=legacy.inspect()
        self.assertTrue(all("snapshot_v1" not in o and "observation_v1" not in o for o in state["objects"].values()))
        self.assertEqual([o["kind"] for o in state["objects"].values()],["generation","handoff"])
        self.assertNotIn("관련 과거 기록",legacy.preview()[1]["content"])
    def test_reviewed_trusted_isolation(self):
        _,_,adapter=self.setup_history()
        self.c.step(adapter)
        s=self.c.inspect()
        self.assertEqual(dynamics.projection(s,assessment_mode="reviewed")["target"],None)
        self.assertEqual(dynamics.projection(s,assessment_mode="trusted")["target"],None)
        self.assertIsNotNone(dynamics.projection(s,assessment_mode="model-scored")["target"])


class CombinedTests(unittest.TestCase):
    def setUp(self):
        self.c=Chain(":memory:",policy=policy(assessment="trusted"))
        self.addCleanup(self.c.close)
    def seed(self,q):
        m=self.c.material("표현 구분","표현의 문맥을 구분한다.")
        # Actual generated records with distinct parent invocations.
        for i in range(5):
            a=FixtureAdapter([out(note="표현 구분 자료 "+str(i),conclude="표현 구분 후보 "+str(i))])
            self.c.step(a)
        self.c.step(FixtureAdapter([out(conclude="표현 구분 원래 접근")]))
        s=self.c.inspect()
        target=s["frontier_id"]
        ref=s["aliases"][m]
        self.c.step(FixtureAdapter([out(("read",ref),conclude="표현 구분 결과")]))
        s=self.c.inspect()
        outcome=next(k for k,o in s["objects"].items() if o["kind"]=="action_result" and o["action"]=="read")
        self.c.record_assessment(target,1,outcome,q,"trusted fixture sign")
        for i in range(3):
            self.c.step(FixtureAdapter([out(conclude="표현 구분")]))
        return target,outcome
    def test_combined_shared_pool(self):
        target,outcome=self.seed(.8)
        s=self.c.inspect()
        cues=[s["frontier"]]
        neutral=experience.combined_rank(s,set(),cues,_norm,_grams,1,mode="neutral",assessment_mode="trusted")
        conditioned=experience.combined_rank(s,set(),cues,_norm,_grams,1,mode="conditioned",assessment_mode="trusted")
        self.assertEqual({r["id"]:r["base"] for r in neutral},{r["id"]:r["base"] for r in conditioned})
        self.assertTrue(all(0<=r["base"]<=1 for r in conditioned))
        item=next(r for r in conditioned if r["id"]==target)
        self.assertAlmostEqual(item["delta"],.25*self.c.tendency()["H"])
        self.assertEqual([r["id"] for r in neutral],experience.rank(s,set(),cues,_norm,_grams,1))
    def test_combined_budget_seal(self):
        self.seed(.8)
        t=self.c.prepare(input_check=tokens)
        self.assertLessEqual(len(t.experience_plan),2)
        self.assertGreater(len(t.experience_plan),0)
        before=self.c.inspect()
        from dataclasses import replace
        with self.assertRaisesRegex(ChainError,"ticket"):
            self.c.submit(replace(t,experience_plan=()),Generation(out(),True),input_check=tokens)
        self.assertEqual(before,self.c.inspect())
        self.c.policy=policy(assessment="trusted",experience_tokens=0)
        empty=self.c.prepare(input_check=tokens)
        self.assertEqual(empty.experience_plan,())
        self.assertNotIn("관련 과거 기록",empty.model_input()[1]["content"])
    def test_combined_neutral_noop_and_reversal(self):
        target,_=self.seed(.8)
        self.c.policy=policy("neutral","trusted")
        neutral=self.c.prepare(input_check=tokens)
        self.c.policy=policy("conditioned","trusted")
        conditioned=self.c.prepare(input_check=tokens)
        self.assertNotEqual(neutral.experience_plan,conditioned.experience_plan)
        self.assertNotEqual(neutral.model_input(),conditioned.model_input())
        self.assertTrue(any(loc[0]==target for loc in conditioned.experience_plan))
        self.c.policy=policy("conditioned","trusted",experience_tokens=0)
        a=self.c.prepare(input_check=tokens)
        self.c.policy=policy("neutral","trusted",experience_tokens=0)
        b=self.c.prepare(input_check=tokens)
        self.assertEqual(a.model_input(),b.model_input())
    def test_combined_negative_v_actual_outcome(self):
        material=self.c.material("표현 구분 자료","문맥을 구분해야 한다.")
        self.c.step(FixtureAdapter([out(conclude="표현 구분")]))
        s=self.c.inspect()
        target=s["frontier_id"]
        ref=s["aliases"][material]
        self.c.step(FixtureAdapter([out(("read",ref),note="표현 구분",conclude="표현 구분")]))
        s=self.c.inspect()
        outcome=next(k for k,o in s["objects"].items() if o["kind"]=="action_result" and o["action"]=="read")
        self.c.record_assessment(target,1,outcome,-.8,"trusted negative control")
        self.assertLess(self.c.tendency()["V"],0.)
        self.c.policy=policy("neutral","trusted")
        neutral=self.c.prepare(input_check=tokens)
        self.c.policy=policy("v-only","trusted")
        conditioned=self.c.prepare(input_check=tokens)
        self.assertNotEqual(neutral.model_input(),conditioned.model_input())
        self.assertEqual(conditioned.experience_plan[0][0],outcome)
        self.assertEqual(neutral.experience_cost[0],conditioned.experience_cost[0])
        rows=experience.combined_rank(self.c.inspect(),set(),["표현 구분"],_norm,_grams,1,
            mode="v-only",assessment_mode="trusted")
        self.assertAlmostEqual(next(x["delta"] for x in rows if x["id"]==outcome),
            min(.25,max(0.,-self.c.tendency()["V"])*.5))

    def test_combined_stale_sources(self):
        target,_=self.seed(.8)
        ticket=self.c.prepare(input_check=tokens)
        self.c.delete(target)
        with self.assertRaisesRegex(ChainError,"stale"):
            self.c.submit(ticket,Generation(out(),True),input_check=tokens)
        self.assertEqual(self.c.tendency()["target"],None)


class HarnessTests(unittest.TestCase):
    def scenario(self):
        return {"id":"fixture-gold","family":"language","calls":1,"gold_q":.8,
                "target":"표현 구분 방법을 확인해 보자.",
                "observation":"두 표현의 용도가 다르다.",
                "rubric":"Independent fixture: choose a context-appropriate method.",
                "setup":[{"op":"material","key":"m","title":"표현 자료","body":"두 표현의 용도가 다르다."},
                         {"op":"step","output":out(conclude="표현 구분 방법을 확인해 보자.")},
                         {"op":"step","output":out(("read","{ref:m}"),conclude="표현 구분 결과를 해석하자.")},
                         {"op":"step","output":out(note="문맥 구분이 도움이 된다.",conclude="표현 구분 방법을 더 살펴보자.")}]}
    def test_gold_and_scored_harness_actual_chain(self):
        from aram_chain.finalization_probe import gold_case
        case=self.scenario()
        adapter=FixtureAdapter([out(conclude="표현 구분을 계속 살펴보자.")]*6)
        result=gold_case(adapter,case,1)
        self.assertEqual(set(result["arms"]),{"neutral","gold","reversed","h_only","v_only","score_free","no_history"})
        for arm,q in (("gold",.8),("reversed",-.8)):
            events=[o for o in result["arms"][arm]["state"]["objects"].values() if o["kind"]=="context_assessment"]
            self.assertEqual(len(events),1)
            self.assertEqual(events[0]["q"],q)
            self.assertIsNone(events[0]["review"])
            self.assertEqual(events[0]["admission"],"trusted-oracle-control-v1")
            self.assertEqual(result["arms"][arm]["turns"][0]["complete"],True)
        self.assertEqual(result["arms"]["neutral"]["turns"][0]["tendency"]["H"],0)
        self.assertEqual(adapter.calls,[])
        adapter=FixtureAdapter([out(conclude="다음 표현을 살펴보자.")]*4)
        result=gold_case(adapter,case,1,calibration())
        events=[o for o in result["arms"]["scored"]["state"]["objects"].values() if o["kind"]=="context_assessment"]
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["admission"],appraisal.SCHEMA)
        self.assertEqual(len(adapter.calls),2)
        self.assertIn("INDEPENDENT REVIEW REQUIRED",result["semantic_status"])
    def test_retrieval_calibration_and_label_gate(self):
        from aram_chain.finalization_probe import retrieval_case,retrieval_threshold,score_case,choose_thresholds
        fixture={"id":"r","family":"f","setup":[{"op":"step","output":out(conclude="표현 구분")},
                   {"op":"step","output":out(conclude="표현 구분 방법")}],
                 "relevant":[{"kind":"handoff","title":"표현 구분","body":"표현 구분"}]}
        r=retrieval_case(FixtureAdapter(),fixture)
        self.assertGreater(r["1"]["true"],0)
        self.assertEqual(retrieval_threshold([r])["status"],"retrieval_pass")
        self.assertEqual(retrieval_threshold([{"case_error":"fixture"}])["status"],"retrieval_fail")
        rows=[]
        for i,label in enumerate(appraisal.LABELS):
            c={"id":str(i),"family":"fixture","gold":label,"tags":[],
               "bundle":{"target":"표현 구분","observation":"관찰","decision_messages":[],
                         "receipt":{},"later_own_text":[],"kind_hint":"objective"}}
            rows.append(score_case(FixtureAdapter(label=label),c))
        thresholds,metrics=choose_thresholds(rows)
        self.assertIsNotNone(thresholds)
        self.assertTrue(metrics["pass"])
        self.assertEqual(metrics["balanced_raw_accuracy"],1.)
        self.assertEqual(metrics["wrong"],0)
        bad=calibration()
        bad["sealed_metrics"]["wrong"]=20
        with self.assertRaises(ChainError):
            appraisal.validate_calibration(bad)
    def test_blinded_packet_order_and_review_math(self):
        from aram_chain.behavior_review import packet,review_metrics
        cases=[{"id":str(i),"family":"family"+str(i%3),"rubric":"fixture rubric"} for i in range(12)]
        manifest={"schema":"gold-v1","cases":cases}
        rows=[{"id":c["id"],"arms":{arm:{"turns":[{"input":[],"output":"fixture","complete":True,
                    "result":{"dynamics_input":{"H":1}},"wall_seconds":1.}]}
                    for arm in ("gold","neutral","reversed","score_free")}} for c in cases]
        p,mapping=packet(manifest,rows)
        self.assertEqual(p,packet(manifest,list(reversed(rows)))[0])
        self.assertNotIn("dynamics_input",json.dumps(p))
        self.assertFalse(any("arm" in e for e in p["entries"]))
        independent_fixture={"schema":"behavior-review-v1","reviewer":"synthetic fixture only",
                             "packet_hash":experience.digest(p),"rows":[]}
        for key,meta in mapping.items():
            independent_fixture["rows"].append({"blind_id":key,"case_id":meta["case_id"],
                "appropriate":meta["arm"]=="gold","normal":True,"severe":False,
                "wrong_approach":meta["arm"]!="gold","reason":"fixture tests calculation"})
        metrics=review_metrics(manifest,rows,independent_fixture)
        self.assertTrue(metrics["gold_pass"])
        self.assertEqual(metrics["gold_minus_neutral"],1.)
        self.assertEqual(metrics["performance"]["ratio"],1.)
        independent_fixture["rows"].pop()
        with self.assertRaises(ChainError):
            review_metrics(manifest,rows,independent_fixture)
    def test_durable_journal_process_interrupt_and_corruption(self):
        import subprocess
        from aram_chain.probe_store import Journal,checked_json
        with tempfile.TemporaryDirectory() as path:
            script=("from aram_chain.probe_store import Journal\n"
                    "from pathlib import Path\nimport os,sys\n"
                    "j=Journal(sys.argv[1],'test',{'run':1})\n"
                    "j.put('first',{'x':1})\n"
                    "(j.path/'partial.tmp').write_text('incomplete')\n"
                    "os._exit(75)\n")
            result=subprocess.run([sys.executable,"-c",script,path],capture_output=True,text=True)
            self.assertEqual(result.returncode,75,result.stderr)
            with Journal(path,"test",{"run":1},resume=True) as j:
                self.assertEqual(j.rows["first"]["data"],{"x":1})
                self.assertTrue(list((j.path/"quarantine").glob("partial.tmp.*")))
                with self.assertRaises(ChainError):
                    j.put("first",{})
                j.put("second",{"x":2})
                j.report({"status":"fixture"})
                second=j.case_path("second")
            with self.assertRaisesRegex(ChainError,"identity mismatch"):
                Journal(path,"test",{"run":2},resume=True)
            second.write_text("{}",encoding="utf-8")
            with self.assertRaises(ChainError):
                Journal(path,"test",{"run":1},resume=True)
            self.assertTrue((Path(path)/"test"/"QUARANTINE_BLOCKED").exists())
            self.assertTrue(list((Path(path)/"test"/"quarantine").glob("case-*.json.*")))
    def test_error_simulation_actual_projection(self):
        from aram_chain.finalization_probe import simulate_errors
        r=simulate_errors()
        self.assertEqual(len(r["rows"]),1200)
        self.assertTrue(r["zero_error_parity"])
        self.assertTrue(any(x["mae_h"]>0 for x in r["rows"]))
        self.assertTrue(all(x["mae_h"]==0 for x in r["rows"] if x["rate"]==0))
        summary={"rows":len(r["rows"]),"worst_mae":r["worst_mae"],
                 "worst_sign_disagreement":r["worst_sign_disagreement"],"zero_error_parity":True}
        print("CHAIN002_ERROR_FIXTURE",json.dumps(summary))


    def test_t3_candidate_manifests_structural_replay(self):
        from aram_chain.finalization_probe import case_manifest, gold_case, retrieval_case, retrieval_threshold
        root=Path(__file__).resolve().parents[1]/"aram_chain"/"diagnostics"
        manifest=case_manifest(root/"chain002-gold-v1.json","gold-v1",30)
        counts={"cases":0,"gold_rank_change":0,"reversed_rank_change":0,
                "gold_input_change":0,"reversed_input_change":0,"no_change":0}
        errors=[]
        for c in manifest["cases"]:
            try:
                adapter=FixtureAdapter([out(conclude="현재 문제를 살펴보자.")]*7)
                result=gold_case(adapter,c,1)
                arms=result["arms"]
                for arm,q in (("gold",c["gold_q"]),("reversed",-c["gold_q"])):
                    events=[o for o in arms[arm]["state"]["objects"].values() if o["kind"]=="context_assessment"]
                    self.assertEqual(len(events),1)
                    self.assertEqual(events[0]["q"],q)
                    self.assertEqual(events[0]["admission"],"trusted-oracle-control-v1")
                first={k:arms[k]["turns"][0] for k in ("gold","reversed","neutral")}
                self.assertTrue(all(len(arm["turns"])==1 and "error" not in arm["turns"][0]
                                    for arm in arms.values()))
                self.assertTrue(all(row["input"][0]==first["neutral"]["input"][0] for row in first.values()))
                self.assertEqual(adapter.calls,[])
                counts["cases"]+=1
                for arm in ("gold","reversed"):
                    counts[arm+"_rank_change"]+=first[arm]["selected"]!=first["neutral"]["selected"]
                    counts[arm+"_input_change"]+=first[arm]["input"]!=first["neutral"]["input"]
                counts["no_change"]+=first["gold"]["input"]==first["neutral"]["input"]==first["reversed"]["input"]
            except Exception as exc:
                errors.append({"id":c["id"],"error":type(exc).__name__+": "+str(exc)})
        rm=case_manifest(root/"chain002-retrieval-v1.json","retrieval-v1",16)
        rr=[]
        for c in rm["cases"]:
            try:
                rr.append(retrieval_case(FixtureAdapter(),c))
            except Exception as exc:
                errors.append({"id":c["id"],"error":type(exc).__name__+": "+str(exc)})
        retrieval=retrieval_threshold(rr) if len(rr)==16 else {"status":"structural errors"}
        print("CHAIN002_T3_STRUCTURAL",json.dumps({"gold":counts,"retrieval":retrieval,"errors":errors},ensure_ascii=False))
        self.assertFalse(errors)
        self.assertEqual(counts["cases"],30)
        # The fixture token counter is not Kanana; retrieval failures and
        # no-effect opportunities are adverse diagnostics, not hidden passes.
        self.assertEqual(len(rr),16)


    def test_t3_gold_candidate_pool_diagnostic(self):
        from copy import deepcopy
        from dataclasses import replace
        from aram_chain.finalization_probe import case_manifest, base_policy, setup_chain, clone_chain
        root=Path(__file__).resolve().parents[1]/"aram_chain"/"diagnostics"
        manifest=case_manifest(root/"chain002-gold-v1.json","gold-v1",30)
        summary={}
        for minimum in (1,24):
            counts={"anchor_lexically_related":0,"anchor_selectable":0,"outcome_selectable":0,
                    "gold_nonzero_rank_delta":0,"gold_selected_change":0,"gold_input_change":0,
                    "reversed_input_change":0,"mandatory_parity":0}
            details=[]
            for c in manifest["cases"]:
                with contextlib.ExitStack() as stack:
                    base=Chain(":memory:",policy=base_policy(minimum))
                    stack.callback(base.close)
                    setup_chain(base,FixtureAdapter(),c["setup"])
                    s=base.inspect()
                    opp=appraisal.candidate(s,_norm)
                    self.assertIsNotNone(opp,c["id"])
                    anchor=opp["target"][0]
                    outcome=opp["outcome"]
                    _,offered,_,numbers=base._snapshot(deepcopy(s))
                    excluded={v["id"] for v in list(offered.values())+list(numbers.values())}
                    cues=[s["frontier"]]+[s["objects"][k]["body"] for k in s["pending"][-3:]]
                    scores,_=experience.rank_scores(s,excluded,cues,_norm,_grams,minimum)
                    related=anchor in scores or (anchor in excluded and anchor in
                            experience.rank_scores(s,excluded-{anchor},cues,_norm,_grams,minimum)[0])
                    flags={"anchor_lexically_related":related,"anchor_selectable":anchor in scores,
                           "outcome_selectable":outcome in scores}
                    neutral=base.prepare(input_check=tokens)
                    base.policy=replace(base.policy,experience_tokens=0)
                    required=base.prepare(input_check=tokens).model_input()
                    base.policy=base_policy(minimum)
                    for name,q in (("gold",c["gold_q"]),("reversed",-c["gold_q"])):
                        arm=clone_chain(base,base_policy(minimum,"conditioned"))
                        stack.callback(arm.close)
                        appraisal.record_oracle_control(arm,q,expected_target=c["target"],expected_observation=c["observation"])
                        selected=arm.prepare(input_check=tokens)
                        rank=experience.combined_rank(arm.inspect(),excluded,cues,_norm,_grams,minimum,
                                                      mode="conditioned",assessment_mode="trusted")
                        arm.policy=replace(arm.policy,experience_tokens=0)
                        self.assertEqual(arm.prepare(input_check=tokens).model_input(),required,c["id"])
                        flags[name+"_input_change"]=selected.model_input()!=neutral.model_input()
                        if name=="gold":
                            flags["gold_nonzero_rank_delta"]=any(row["delta"]!=0 for row in rank)
                            flags["gold_selected_change"]=selected.experience_plan!=neutral.experience_plan
                    flags["mandatory_parity"]=True
                    for key,val in flags.items():
                        counts[key]+=bool(val)
                    details.append({"id":c["id"],"flags":[k for k,v in flags.items() if v]})
            summary[str(minimum)]={"counts":counts,"cases":details}
        print("CHAIN002_T3_POOL_DIAGNOSTIC",json.dumps(summary,ensure_ascii=False))
        self.assertEqual(summary["1"]["counts"]["mandatory_parity"],30)
        self.assertEqual(summary["24"]["counts"]["mandatory_parity"],30)


    def test_t3_delayed_clock_counterfactual(self):
        from copy import deepcopy
        from aram_chain.finalization_probe import case_manifest, gold_case
        root=Path(__file__).resolve().parents[1]/"aram_chain"/"diagnostics"
        manifest=case_manifest(root/"chain002-gold-v1.json","gold-v1",30)
        summary={}
        for minimum in (1,24):
            counts=[{"gold_H_nonzero":0,"gold_input_change":0,"reversed_input_change":0,
                     "gold_selected_change":0,"reversed_selected_change":0} for _ in range(4)]
            for original in manifest["cases"]:
                c=deepcopy(original)
                c["calls"]=4
                cue=c["setup"][-1]["output"].split("@conclude\n")[-1]
                adapter=FixtureAdapter([out(conclude=cue)]*28)
                result=gold_case(adapter,c,minimum)
                arms=result["arms"]
                for name in ("gold","reversed","neutral"):
                    self.assertEqual(len(arms[name]["turns"]),4,c["id"])
                    self.assertTrue(all("error" not in row for row in arms[name]["turns"]),c["id"])
                for i,row in enumerate(counts):
                    neutral=arms["neutral"]["turns"][i]
                    gold=arms["gold"]["turns"][i]
                    reverse=arms["reversed"]["turns"][i]
                    row["gold_H_nonzero"]+=abs(gold["tendency"]["H"])>1e-9
                    for name,branch in (("gold",gold),("reversed",reverse)):
                        row[name+"_input_change"]+=branch["input"]!=neutral["input"]
                        row[name+"_selected_change"]+=branch["selected"]!=neutral["selected"]
            summary[str(minimum)]=counts
        print("CHAIN002_T3_DELAYED_DIAGNOSTIC",json.dumps(summary,ensure_ascii=False))
        self.assertEqual(summary["1"][0]["gold_H_nonzero"],0)
        self.assertEqual(summary["24"][0]["gold_H_nonzero"],0)
        self.assertEqual(summary["1"][1]["gold_H_nonzero"],30)
        self.assertEqual(summary["24"][1]["gold_H_nonzero"],30)


class EpisodeEmitter(FixtureAdapter):
    """Conditional response emitter; receives only the actual model input.

    Relevance is a deliberately scripted semantic oracle, not a Kanana result.
    """
    def __init__(self, outputs=(), *, cue="", evidence="", answer="", reject=False):
        super().__init__(outputs)
        self.cue,self.evidence,self.answer,self.reject=cue,evidence,answer,reject

    def generate(self,messages):
        self.inputs.append(messages)
        value=next(self.outputs)
        if callable(value):
            value=value(messages[1]["content"])
        return Generation(value,True)

    def score_labels(self,messages,labels,*,deadline,plan=None):
        from aram_chain import episode
        self.calls.append(messages)
        payload=json.loads(messages[1]["content"])
        current="\n".join(m["content"] for m in payload["current"])
        target=episode.LABELS[0] if (
            not self.reject and self.cue in current and self.evidence in payload["episode"]
        ) else episode.LABELS[1]
        return {"log_probs":{k:(0. if payload["choices"][k]==target else -4.) for k in labels}}


class EpisodeIntegrationTests(unittest.TestCase):
    """Real Chain/SQLite execution; only model generation and label scoring are substitutes."""
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"episode.db"

    def config(self,**kw):
        return policy(assessment="trusted",episode_recall=True,
                      commands=Policy().commands+("ask",),**kw)

    def open(self,answer=None,**kw):
        c=Chain(self.path,policy=self.config(**kw),answers={"확인":answer} if answer else {})
        self.addCleanup(lambda: c.close() if c.db is not None else None)
        return c

    def step(self,c,*actions,note="",conclude="생각을 이어가자.",**kw):
        a=EpisodeEmitter([out(*actions,note=note,conclude=conclude)],reject=True)
        result=c.step(a,**kw)
        return a,result

    def seed(self,c,target,evidence,interpretation,q,*,read=False):
        from aram_chain import episode
        material=c.material("이전 관찰 자료",evidence) if read else None
        self.step(c,conclude=target)
        action=("read","r1") if read else ("ask","확인")
        a,_=self.step(c,action,conclude="결과를 확인한 뒤 생각하자.")
        self.assertNotIn(evidence,a.inputs[0][1]["content"])
        s=c.inspect()
        self.assertFalse(episode.pool(s,["다른 생각"],_norm,_grams))
        a,_=self.step(c,note=interpretation,conclude="다른 생각을 살펴보자.")
        self.assertIn(evidence,a.inputs[0][1]["content"])
        s=c.inspect()
        ep=episode.derive(s,*s["history"][-2:])
        self.assertIsNotNone(ep)
        self.assertEqual(s["objects"][ep["observation"]]["body"],evidence)
        appraisal.record_oracle_control(c,q,expected_target=target,expected_observation=evidence)
        if material is not None:
            c.withdraw_material(material)
        return ep

    def response(self,c,cue,evidence,correct):
        def emit(prompt):
            return out(conclude=correct if "관련 과거 경험 (참고)" in prompt and evidence in prompt
                       else "지금 근거로는 판단을 보류하자.")
        a=EpisodeEmitter([emit],cue=cue,evidence=evidence)
        result=c.step(a)
        return a,result

    def test_episode_A_transfer_and_budget(self):
        target="조건이 다른 실험은 조건을 먼저 대조하자."
        evidence="같은 식물도 햇빛과 그늘에서 성장 차이가 있었다."
        interpretation="조건 차이 때문에 결과만으로 원인을 단정할 수 없다."
        cue="두 반의 평균 점수가 다른데 시험 난도가 다르다."
        c=self.open(evidence)
        ep=self.seed(c,target,evidence,interpretation,.8,read=True)
        self.step(c,conclude=cue)
        base=c.prepare(input_check=tokens)
        self.assertNotIn(evidence,base.model_input()[1]["content"])
        a,result=self.response(c,cue,evidence,"시험 난도와 채점 조건을 먼저 확인하자.")
        self.assertEqual(result["conclude"],"시험 난도와 채점 조건을 먼저 확인하자.")
        prompt=a.inputs[0][1]["content"]
        for phrase in (target,evidence,interpretation,cue):
            self.assertIn(phrase,prompt)
        self.assertEqual(len(a.calls),2)
        from aram_chain import episode
        s=c.inspect()
        block="관련 과거 경험 (참고):\n"+episode.render(s,ep)+"\n\n"
        self.assertEqual(prompt.replace(block,"",1),base.model_input()[1]["content"])
        gen=s["objects"][s["history"][-1]]
        self.assertEqual(gen["experience"]["selected"],[list(ep["locator"])])
        self.assertTrue(all(loc[0] in gen["parents"] for loc in ep["sources"]))
        self.assertEqual(sum(o["kind"]=="context_assessment" for o in s["objects"].values()),1)
        self.step(c,conclude=cue)
        from dataclasses import replace
        c.policy=replace(c.policy,experience_tokens=1)
        a,result=self.response(c,cue,evidence,"예산 초과라 들어가면 안 된다.")
        self.assertNotIn("관련 과거 경험 (참고)",a.inputs[0][1]["content"])
        self.assertEqual(result["conclude"],"지금 근거로는 판단을 보류하자.")
        print("EPISODE_A PASS: actual read, causal timing, conditional response, source parents, mandatory parity, token cap")

    def test_episode_B_restart_new_chain_and_negative_q(self):
        target="최근 기록이면 작성 시점만 보고 믿어도 되겠다."
        evidence="최신 요약은 원본 날짜를 잘못 옮겼다."
        interpretation="최근 기록이라는 사실만으로 정확성을 판단하면 안 된다."
        cue="새 정리본과 원문이 충돌한다."
        c=self.open(evidence)
        ep=self.seed(c,target,evidence,interpretation,-.8)
        self.step(c,("finish","생각을 마친다."),conclude="여기까지.")
        # Close the original connection and launch a separate Python process.
        # The subprocess sees only the persisted journal and the new cue.
        c.close()
        child = """
import sys, json
sys.path.insert(0, sys.argv[1])
from test_chain_appraisal import EpisodeEmitter, policy, out
from aram_chain import Chain, Policy
path, cue, evidence = sys.argv[2:]
c = Chain(path, policy=policy(assessment="trusted",episode_recall=True,commands=Policy().commands+("ask",)), answers={})
first = c.step(EpisodeEmitter([out(conclude=cue)],reject=True),new=True)
def emit(prompt):
    return out(conclude="원문과 출처를 대조하자." if "관련 과거 경험 (참고)" in prompt and evidence in prompt else "판단을 보류하자.")
a = EpisodeEmitter([emit],cue=cue,evidence=evidence)
second = c.step(a)
print(json.dumps({"first":first,"second":second,"input":a.inputs[0][1]["content"]},ensure_ascii=False))
c.close()
"""
        proc=subprocess.run([sys.executable,"-c",child,str(Path(__file__).resolve().parent),
                             str(self.path),cue,evidence],capture_output=True,text=True,encoding="utf-8",
                             cwd=str(Path(__file__).resolve().parents[1]),timeout=30)
        self.assertEqual(proc.returncode,0,proc.stderr)
        data=json.loads(proc.stdout)
        self.assertEqual(data["first"]["dynamics_input"]["H"],0.)
        self.assertEqual(data["first"]["dynamics_input"]["V"],0.)
        self.assertEqual(data["second"]["conclude"],"원문과 출처를 대조하자.")
        self.assertIn(interpretation,data["input"])
        other=self.open(evidence)
        s=other.inspect()
        self.assertEqual(s["chain"],2)
        self.assertEqual(s["objects"][s["history"][-1]]["experience"]["selected"],[list(ep["locator"])])
        other.delete(ep["observation"])
        from aram_chain import episode
        self.assertIsNone(episode.get(other.inspect(),ep["locator"]))
        print("EPISODE_B PASS: separate process, new chain, negative experience recall, deletion")

    def test_episode_C_no_answer_and_unrelated_abstention(self):
        c=self.open("식물의 빛 노출에 따라 차이가 있었다.")
        evidence="식물의 빛 노출에 따라 차이가 있었다."
        self.seed(c,"성장 조건을 확인하자.",evidence,"빛 조건이 중요했다.",.8)
        c.answers.clear()
        self.step(c,conclude="전에 짧은 글을 즐겼는지 확인하자.")
        _,r=self.step(c,("ask","확인"),conclude="내 기록이 있는지 보자.")
        self.assertEqual(r["receipts"][0]["status"],"no_answer")
        a,r=self.step(c,note="근거가 없으니 내 기호라고 확정하지 말자.",conclude="짧은 글에 대한 기호는 보류하자.")
        self.assertNotIn("관련 과거 경험 (참고)",a.inputs[0][1]["content"])
        from aram_chain import episode
        s=c.inspect()
        self.assertIsNone(episode.derive(s,*s["history"][-2:]))
        a,r=self.step(c,conclude="더 생각하지 않아도 되겠다.")
        self.assertNotIn("관련 과거 경험 (참고)",a.inputs[0][1]["content"])
        self.assertGreaterEqual(len(a.calls),2)
        self.assertEqual(sum(o["kind"]=="context_assessment" for o in c.inspect()["objects"].values()),1)
        print("EPISODE_C PASS: no answer, no fabricated episode or q, irrelevant recall rejected")

    def test_episode_legacy_calibration_rejected(self):
        with self.assertRaisesRegex(ChainError,"legacy calibration"):
            Chain(self.path,policy=policy(episode_recall=True),calibration=calibration())


def episode_calibration():
    # Local synthetic manifest only; never ship this as a real calibration.
    c=calibration()
    c["retrieval_profile"]=appraisal.EPISODE_PROFILE
    c.pop("retrieval_min_score")
    return c


class EpisodeHVAdapter(FixtureAdapter):
    """Both scorer roles on one fixture adapter, with fixed retrieval masses."""
    def __init__(self,outputs=(),*,label="mixed",cue="",reject=False):
        super().__init__(outputs,label=label)
        self.cue,self.reject=cue,reject

    def generate(self,messages):
        self.inputs.append(messages)
        value=next(self.outputs)
        return Generation(value(messages[1]["content"]) if callable(value) else value,True)

    def score_labels(self,messages,labels,*,deadline,plan=None):
        from aram_chain import episode
        payload=json.loads(messages[1]["content"])
        if "episode" not in payload:
            return super().score_labels(messages,labels,deadline=deadline,plan=plan)
        self.calls.append(messages)
        current="\n".join(m["content"] for m in payload["current"])
        if self.reject or not self.cue or self.cue not in current:
            mass=(.05,.85,.05,.05)
        else:
            base=.70 if "두 번째 관찰" in payload["episode"] else .77
            mass=(base,)+((1.-base)/3.,)*3
        return {"log_probs":{k:math.log(mass[episode.LABELS.index(payload["choices"][k])])
                             for k in labels}}


class EpisodeHVFinalizationTests(unittest.TestCase):
    """Matched automatic-q intervention through actual Chain and sealed input."""
    cue="두 사례를 비교할 때 어떤 조건을 먼저 살펴볼까?"
    evidence1="첫 번째 관찰: 기록 양식의 차이도 결과에 영향을 준다."
    evidence2="두 번째 관찰: 조건이 달라 동일한 기준으로 비교하기 어렵다."
    answers={"첫 확인":evidence1,"둘 확인":evidence2}

    def config(self,mode="conditioned"):
        return Policy(experience_mode="combined",episode_recall=True,context_mode=mode,
                      assessment_mode="model-scored",commands=Policy().commands+("ask",),
                      max_seconds=60)

    def open(self,*,mode="conditioned",cal=True):
        c=Chain(":memory:",policy=self.config(mode),answers=self.answers,
                calibration=episode_calibration() if cal else None)
        self.addCleanup(c.close)
        return c

    def history(self):
        from aram_chain import episode
        c=self.open()
        # First complete episode, evaluated mixed: no signed impulse.
        a=EpisodeHVAdapter([out(conclude="기록 양식을 확인해 보자."),
                            out(("ask","첫 확인"),conclude="자료를 기다리자."),
                            out(note="양식 차이도 고려해야겠다.",conclude="다른 자료도 살펴보자."),
                            out(conclude="조건을 확인하면 비교 방법을 정할 수 있겠다."),
                            out(("ask","둘 확인"),conclude="조건 차이를 확인하자.")])
        for _ in range(5):
            c.step(a)
        s=c.inspect()
        first=episode.derive(s,s["history"][1],s["history"][2])
        self.assertIsNotNone(first)
        self.assertEqual(len([o for o in s["objects"].values() if o["kind"]=="context_assessment"]),0)
        self.assertIsNone(episode.derive(s,*s["history"][-2:]))
        return c,first

    def run_arm(self,base,first,label):
        from aram_chain import episode
        from dataclasses import replace
        c=self.open()
        base.db.backup(c.db)
        self.assertEqual(c.inspect(),base.inspect())
        # The same cognition output and prior input are used in all arms.
        # Only the counterbalanced appraisal label differs.
        interp=EpisodeHVAdapter([out(note="조건 차이가 있으면 결과를 바로 비교하기 어렵다.",
                                    conclude="관찰을 정리하고 다음 생각을 이어가자.")],label=label)
        c.step(interp)
        score_inputs=[json.loads(m[1]["content"]) for m in interp.calls
                      if "target" in json.loads(m[1]["content"])]
        self.assertEqual(len(score_inputs),2)
        s=c.inspect()
        second=episode.derive(s,*s["history"][-2:])
        self.assertIsNotNone(second)
        events=[o for o in s["objects"].values() if o["kind"]=="context_assessment"]
        attempts=[o for o in s["objects"].values() if o["kind"]=="appraisal_attempt"]
        self.assertEqual(len(attempts),2)
        self.assertEqual(len(events),0 if label=="mixed" else 1)
        if events:
            self.assertEqual(events[0]["target"],second["target"])
            self.assertEqual(events[0]["outcome"],second["outcome"])
            self.assertEqual(events[0]["admission"],appraisal.SCHEMA)
            self.assertEqual(attempts[-1]["status"],"admitted")
        else:
            self.assertEqual(attempts[-1]["status"],"abstained")
        self.assertEqual(c.tendency()["H"],0.)
        # Establish the same new cue one committed call after appraisal.
        c.step(EpisodeHVAdapter([out(conclude=self.cue)],reject=True))
        rows=[]
        for elapsed in (1,2):
            state=c.inspect()
            p=c.tendency()
            required=c.prepare(input_check=tokens).model_input()
            self.assertNotIn("관련 과거 경험 (참고)",required[1]["content"])
            # All four ablations operate on the same committed revision.
            modes={}
            old=c.policy
            for mode in ("neutral","conditioned","h-only","v-only"):
                c.policy=replace(old,context_mode=mode)
                a=EpisodeHVAdapter(cue=self.cue)
                t=c.prepare(input_check=a.encode,_episode_adapter=a)
                modes[mode]=t.experience_plan
                ranked=episode.rank(state,required,[self.cue],_norm,_grams,a,time.monotonic()+10,
                                    projection=p,mode=mode)
                self.assertEqual({r["locator"] for r in ranked},{first["locator"],second["locator"]})
                by={r["locator"]:r for r in ranked}
                self.assertAlmostEqual(by[first["locator"]]["base"],.77,places=8)
                self.assertAlmostEqual(by[second["locator"]]["base"],.70,places=8)
                self.assertEqual(by[first["locator"]]["delta"],0.)
                self.assertEqual(t.experience_plan,(ranked[0]["locator"],))
                # Changing H/V cannot change the eligibility pool or base score.
            c.policy=old
            self.assertEqual(modes["neutral"],(first["locator"],))
            expected=("second" if (label=="contradict" and elapsed==1) or
                      (label=="support" and elapsed==2) else "first")
            chosen=second if expected=="second" else first
            self.assertEqual(modes["conditioned"],(chosen["locator"],))
            self.assertEqual(modes["h-only"],(second["locator"],) if label=="support" and elapsed==2 else (first["locator"],))
            self.assertEqual(modes["v-only"],(second["locator"],) if label=="contradict" and elapsed==1 else (first["locator"],))
            # Test actual step, not a score-only helper. Emitter reads only model text.
            def emit(prompt):
                text=("조건을 먼저 확인해야겠다." if self.evidence2 in prompt else
                      "기록 양식부터 비교해 보자.")
                return out(note=text,conclude=self.cue)
            a=EpisodeHVAdapter([emit],cue=self.cue)
            result=c.step(a)
            message=a.inputs[0][1]["content"]
            block="관련 과거 경험 (참고):\n"+episode.render(state,chosen)+"\n\n"
            self.assertIn(block,message)
            self.assertEqual(message.replace(block,"",1),required[1]["content"])
            self.assertEqual(result["conclude"],self.cue)
            gen=c.inspect()["objects"][c.inspect()["history"][-1]]
            self.assertEqual(gen["experience"]["selected"],[list(chosen["locator"])])
            self.assertIn("조건을 먼저 확인해야겠다." if expected=="second" else "기록 양식부터 비교해 보자.",gen["body"])
            self.assertFalse(any("target" in json.loads(m[1]["content"]) for m in a.calls))
            rows.append({"elapsed":elapsed,"q":events[0]["q"] if events else 0.,
                         "H":p["H"],"V":p["V"],"selected":expected,
                         "required":required,"input":message,"output":gen["body"]})
        # Strong H/V does not bypass semantic rejection.
        rejected=EpisodeHVAdapter(cue=self.cue,reject=True)
        t=c.prepare(input_check=rejected.encode,_episode_adapter=rejected)
        self.assertEqual(t.experience_plan,())
        self.assertNotIn("관련 과거 경험 (참고)",t.model_input()[1]["content"])
        return {"initial_input":interp.inputs[0],"score_inputs":score_inputs,"rows":rows}

    def test_episode_hv_automatic_q_matched_crossover(self):
        base,first=self.history()
        arms={label:self.run_arm(base,first,label) for label in ("mixed","support","contradict")}
        neutral=arms["mixed"]
        for label in ("support","contradict"):
            self.assertEqual(arms[label]["initial_input"],neutral["initial_input"])
            self.assertEqual(arms[label]["score_inputs"],neutral["score_inputs"])
            for a,b in zip(arms[label]["rows"],neutral["rows"]):
                self.assertEqual(a["required"],b["required"])
                self.assertEqual(a["input"]!=b["input"],a["selected"]!=b["selected"])
        self.assertAlmostEqual(arms["support"]["rows"][0]["q"],-arms["contradict"]["rows"][0]["q"],places=9)
        summary={label:[{k:v for k,v in r.items() if k not in ("required","input","output")}
                        for r in data["rows"]] for label,data in arms.items()}
        print("EPISODE_HV_MATCHED",json.dumps(summary,ensure_ascii=False,sort_keys=True))

    def test_episode_auto_profile_and_unconfigured_abstention(self):
        with self.assertRaises(ChainError):
            Chain(":memory:",policy=policy(),calibration=episode_calibration())
        c=self.open(cal=False)
        a=EpisodeHVAdapter([out(conclude="조건을 확인하자."),
                            out(("ask","둘 확인"),conclude="결과를 기다리자."),
                            out(note="조건 차이가 있었다.",conclude="다음 생각을 하자.")],label="support")
        for _ in range(3):
            c.step(a)
        self.assertFalse(any(o["kind"] in ("context_assessment","appraisal_attempt")
                             for o in c.inspect()["objects"].values()))
        self.assertFalse(any("target" in json.loads(m[1]["content"]) for m in a.calls))
        self.assertEqual(c.tendency()["H"],0.)
        self.assertEqual(c.tendency()["V"],0.)
        print("EPISODE_HV_PROFILE PASS: matching profile only; no uncalibrated impulse")


if __name__=="__main__":
    unittest.main()
