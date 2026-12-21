import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from aram_v3 import Engine, Action
from aram_v3.store import dump


class Script:
    model="scripted"
    reasoning_supported=True
    def __init__(self):
        self.actions=[]
        self.plans=[]
        self.hook=None
    def generate(self,plan,*,thinking,record,status):
        self.plans.append((plan,thinking))
        if self.hook:
            self.hook()
        a=self.actions.pop(0)
        if isinstance(a,BaseException):
            raise a
        if a.status:
            status(a.status)
        return a


def act(name, **args):
    return Action(name,args,stats={"eval_count":5,"prompt_eval_count":100})


def say(text,thinking=""):
    return Action("say",text=text,thinking=thinking,stats={"eval_count":5,"prompt_eval_count":100})


class Runtime(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"a.sqlite"
        self.now=5000.
        self.model=Script()
        self.open()
    def open(self,**kw):
        self.e=Engine(self.path,model=self.model,clock=lambda:self.now,continuous=True,
                      budget=100,step_tokens=64,**kw)
        self.addCleanup(self.e.close)
    def run_action(self,a):
        self.model.actions.append(a)
        return self.e.advance()
    def test_slots_notes_and_projection_recovery(self):
        self.run_action(act("edit_slot",slot=1,content="조건을 비교한다",reason="관찰"))
        self.run_action(act("write_note",content="아람의 첫 기록"))
        old=self.e.journal.search("아람",0)[0]["id"]
        self.run_action(act("revise_note",id=old,content="아람의 정정 기록",reason="근거 변경"))
        self.run_action(act("stay_silent"))
        self.e.sleep()
        with sqlite3.connect(self.path) as db:
            db.execute("delete from checkpoint")
            db.execute("delete from superseded")
        self.open()
        self.assertEqual(self.e.state["slots"][0],"조건을 비교한다")
        rows=self.e.journal.search("아람",2**63-1)
        self.assertEqual([r["body"] for r in rows],["아람의 정정 기록"])
        self.assertEqual(self.e.journal.event(old)["body"],"아람의 첫 기록")
        self.assertIn("켜짐",self.e.state["signals"][-1])
        self.assertNotIn("갑자기",self.e.state["signals"][-1])
        for sql in ("delete from events","update events set body=''"):
            with self.assertRaises(sqlite3.IntegrityError):
                with self.e.journal.tx():
                    self.e.db.execute(sql)
    def test_inputs_during_generation_not_visible_in_current_lookup(self):
        first=self.e.send("첫 입력")
        self.model.hook=lambda:self.e.send("새로운 단서")
        self.run_action(act("search_memory",keyword="새로운"))
        self.model.hook=None
        last=next(self.e.journal.groups())
        self.assertIn('"records":[]',dump(last["messages"]).replace('\\\"','"'))
        self.run_action(say("받았어"))
        plan=self.model.plans[-1][0]
        self.assertIn("새로운 단서",plan.prefix[0]["content"])
        self.assertGreater(self.e.state["cursor"],first)
        self.assertEqual(self.e.state["left"],90)
    def test_silence_and_deferred(self):
        self.run_action(act("defer",progress="미결 주제",seconds=20))
        self.assertIsNone(self.e.advance())
        left=self.e.state["left"]
        self.e.send("별개 질문")
        self.run_action(say("응"))
        self.assertEqual(self.e.state["mode"],"scheduled")
        self.assertIsNone(self.e.advance())
        self.now+=20
        self.run_action(act("stay_silent"))
        self.assertIn("미결 주제",str(self.model.plans[-1][0].prefix))
        self.assertEqual(self.e.state["mode"],"rest")
        self.assertIsNone(self.e.advance())
        self.assertLessEqual(self.e.state["left"],100)
    def test_equivalent_search_with_new_evidence(self):
        self.e.send("아람은 노트북 사용 중")
        self.run_action(act("search_memory",keyword="아람"))
        self.run_action(act("search_memory",keyword="노트북"))
        self.assertEqual(self.e.state["strikes"],1)
        self.e.send("노트북에 새 기록")
        self.run_action(act("search_memory",keyword="노트북"))
        self.assertEqual(self.e.state["strikes"],0)
        self.run_action(act("search_memory",keyword="노트북"))
        self.run_action(act("search_memory",keyword="노트북"))
        self.assertEqual(self.e.state["mode"],"repeat")
        self.assertIsNone(self.e.advance())
    def test_repeat_progress(self):
        self.run_action(act("think_more",progress="기억 기록의 출처를 먼저 확인할 필요가 있다"))
        self.run_action(act("think_more",progress="기억 기록의 출처를 먼저 확인할 필요가 있다."))
        self.run_action(act("think_more",progress="기억 기록의 출처를 먼저 확인할 필요가 있다!"))
        self.assertEqual(self.e.state["mode"],"repeat")
        self.assertIsNone(self.e.advance())
    def test_experience_ablation_without_training(self):
        feedback=self.e.command("/feedback 사과의 색은 조건별로 확인해야 한다")
        self.run_action(act("learn_from",id=feedback,when="사과",lesson="관찰 근거를 확인한다"))
        self.run_action(act("stay_silent"))
        self.e.send("사과의 색")
        self.run_action(say("확인"))
        self.assertIn("관찰 근거를 확인한다",str(self.model.plans[-1][0].prefix))
        self.e.command("/experience off")
        self.e.send("사과의 색")
        self.run_action(say("확인"))
        self.assertNotIn("관찰 근거를 확인한다",str(self.model.plans[-1][0].prefix))
        self.assertEqual(self.model.plans[-1][0].recalled,[])
    def test_failure_reserved_budget_and_no_automatic_retry(self):
        self.e.send("보존 입력")
        self.run_action(TimeoutError("interrupted"))
        self.assertEqual(self.e.state["left"],36)
        self.assertEqual(self.e.state["cursor"],0)
        self.assertIsNone(self.e.advance())
        self.e.close()
        self.open()
        self.assertIn("갑자기 꺼졌었음",self.e.state["signals"][-1])
        self.e.command("/resume")
        self.run_action(say("복구"))
        self.assertEqual(self.e.state["left"],31)
        self.assertIn("보존 입력",str(self.model.plans[-1][0].prefix))
    def test_bounded(self):
        self.e.command("/continuous off")
        self.run_action(act("think_more",progress="A"))
        self.run_action(act("think_more",progress="B"))
        self.run_action(act("write_note",content="금지"))
        self.assertEqual(self.e.state["mode"],"invalid")
        self.assertFalse(self.e.journal.search("금지",0))
    def test_kill_and_restart(self):
        self.e.sleep()
        code="""
import os,sys
from aram_v3 import Engine
class Crash:
    model='crash'
    def generate(self,plan,*,thinking,record,status):
        record({'message':{'content':'partial'}})
        status('진행 중')
        os._exit(42)
e=Engine(sys.argv[1],model=Crash(),budget=100,step_tokens=64)
e.send('crash input')
e.advance()
"""
        p=subprocess.run([sys.executable,"-c",code,str(self.path)],capture_output=True)
        self.assertEqual(p.returncode,42,p.stderr)
        self.open()
        self.assertEqual(self.e.state["mode"],"fault")
        self.assertEqual(self.e.state["left"],36)
        self.assertEqual(self.e.get_status(),"진행 중")
        self.assertTrue(self.e.db.execute("select 1 from events where kind='stream' and body like '%partial%'").fetchone())
        self.assertIsNone(self.e.advance())
    def test_legacy_v1_preserved(self):
        self.e.close()
        path=Path(self.tmp.name)/"legacy.sqlite"
        with sqlite3.connect(path) as db:
            db.executescript("""
            PRAGMA application_id=0x41524D33; PRAGMA user_version=1;
            CREATE TABLE events(id INTEGER PRIMARY KEY,ts REAL,actor TEXT,kind TEXT,body TEXT,norm TEXT);
            CREATE TABLE checkpoint(id INTEGER PRIMARY KEY,payload TEXT);
            INSERT INTO events VALUES(1,100,'aram','note','예전 노트','예전 노트');
            """)
            db.execute("insert into checkpoint values(1,?)",(dump({"mode":"rest","status":"예전 상태","left":100,"budget":100,"cursor":0}),))
        e=Engine(path,model=self.model)
        self.addCleanup(e.close)
        self.assertEqual(e.journal.event(1)["body"],"예전 노트")
        self.assertEqual(e.journal.search("예전",0)[0]["id"],1)
        self.assertEqual(e.state["progress"],"예전 상태")
    def test_writer_lease(self):
        with self.assertRaises(RuntimeError):
            Engine(self.path,model=self.model)

    def test_audit_and_lesson_revision(self):
        from aram_v3.audit import report
        first=self.e.command("/feedback 첫 판단")
        self.run_action(act("learn_from",id=first,when="사과",lesson="조건 A"))
        lesson=self.e.journal.lesson_candidates()[0]["id"]
        second=self.e.command("/feedback 변경된 조건")
        self.run_action(act("learn_from",id=second,when="사과",lesson="조건 B",replace=lesson))
        self.run_action(act("stay_silent"))
        self.e.send("사과")
        self.run_action(say("확인"))
        self.assertNotIn("조건 A",str(self.model.plans[-1][0].prefix))
        self.assertIn("조건 B",str(self.model.plans[-1][0].prefix))
        self.assertEqual(self.e.journal.event(lesson)["kind"],"lesson")
        r=report(self.path)
        self.assertEqual(r["committed"],4)
        self.assertEqual(r["generated_tokens"],20)
        self.assertIsNone(r["cached_tokens"])
        self.assertEqual(r["lesson_exposures"],1)

    def test_transaction_death_never_commits_partial_note(self):
        self.e.sleep()
        code="""
import os,sys
from aram_v3 import Engine
e=Engine(sys.argv[1])
with e.journal.tx():
    e.journal.append('aram','note','반쪽 기록')
    os._exit(43)
"""
        p=subprocess.run([sys.executable,"-c",code,str(self.path)],capture_output=True)
        self.assertEqual(p.returncode,43,p.stderr)
        self.open()
        self.assertFalse(self.e.journal.search("반쪽",2**63-1))

    def test_new_model_keeps_identity_records(self):
        self.run_action(act("write_note",content="연속 기록"))
        self.run_action(act("stay_silent"))
        self.e.sleep()
        self.model.model="another-model"
        self.open()
        self.assertEqual(self.e.journal.search("연속",0)[0]["body"],"연속 기록")
        self.assertEqual(self.e.state["identity"]["model"],"another-model")
        self.assertEqual(self.e.state["token_scale"],1.0)
