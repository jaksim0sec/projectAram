import sqlite3
import tempfile
import unittest
from pathlib import Path
from aram_v3 import Action, Engine


class Harness(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"v3.db"
        self.now = 100
        self.open()

    def open(self):
        self.e = Engine(self.path, clock=lambda: self.now, budget=10, continuous=True)
        self.addCleanup(self.e.db.close)

    def run_action(self, *args, **kw):
        return self.e.advance(lambda **ctx: Action(*args, **kw))

    def idle(self):
        self.assertIsNone(self.e.advance(lambda **ctx: self.fail("wasted inference")))

    def test_sleep_budget(self):
        self.assertEqual(self.run_action("defer","미결",20,10),"budget")
        self.e.command("/refill")
        self.idle()
        self.e.db.close()
        self.open()
        self.idle()
        self.now += 20
        def wake(**ctx):
            self.assertEqual(ctx["status"],"미결")
            return Action("silent")
        self.assertEqual(self.e.advance(wake),"rest")
        self.idle()

    def test_cycle(self):
        self.run_action("search","아람")
        self.run_action("continue","다른 생각")
        self.assertEqual(self.run_action("search"," 아람  "),"repeat")
        self.idle()
        self.e.send("새 근거")
        self.assertEqual(self.run_action("search","아람"),"ready")

    def test_write(self):
        self.run_action("search","아람")
        self.run_action("note","아람이")
        self.assertEqual(self.run_action("search","아람"),"ready")
        self.assertEqual(self.run_action("note","아람이"),"repeat")
        self.assertEqual(len(self.e.search("아람")),1)
        for sql in ("delete from events","update events set body=''"):
            with self.assertRaises(sqlite3.IntegrityError):
                self.e.db.execute(sql)

    def test_boundary(self):
        self.e.send("첫 입력")
        def interrupted(**ctx):
            self.e.send("두번째")
            return Action("search","두번째")
        self.e.advance(interrupted)
        self.e.db.close()
        self.open()
        def check(**ctx):
            self.assertEqual(ctx["history"][-1][-1],"[]")
            self.assertEqual(ctx["inputs"][0][-1],"두번째")
            return Action("say","응")
        self.e.advance(check)
        self.e.send("셋")
        def again(**ctx):
            self.assertEqual([r[-1] for r in ctx["history"][-3:]],["[]","두번째","응"])
            return Action("silent")
        self.e.advance(again)

    def test_failure(self):
        self.e.send("pending")
        with self.assertRaises(TimeoutError):
            self.e.advance(lambda **ctx: (_ for _ in ()).throw(TimeoutError()))
        self.assertEqual(self.e.state["cursor"],0)
        self.e.command("/pause")
        self.idle()
        self.e.command("/resume")
        self.assertEqual(self.run_action("continue","작업",tokens=10),"budget")
        self.idle()

    def test_limit(self):
        self.e.command("/continuous off")
        self.run_action("continue","A")
        self.run_action("continue","B")
        self.assertEqual(self.run_action("note","불가"),"invalid")
        self.assertFalse(self.e.search("불가"))
        self.idle()

    def test_drive(self):
        calls = []
        def model(**ctx):
            calls.append(self.now)
            return Action("defer","질문",5) if len(calls)==1 else Action("silent")
        def wait(delay):
            if delay is None:
                return False
            self.now += delay
            return True
        self.e.drive(model,wait)
        self.assertEqual(calls,[100,105])

    def test_context(self):
        from aram_v3 import fit_history
        ctx = dict(history=[(i,"aram","say",str(i)) for i in range(12)],
                   max_tokens=4, inputs=["현재"])
        def render(**kw):
            return [r[-1] for r in kw["history"]] + kw["inputs"]
        self.assertEqual(fit_history(ctx,render,10),["8","9","10","11","현재"])
        with self.assertRaises(OverflowError):
            fit_history(ctx,render,4)
