import tempfile
import unittest
from pathlib import Path
from aram_chain import Chain, ChainError, Generation, Policy, ScriptedAdapter
from aram_chain import personal_state


def change(target="피아노", value="긍정", relation="기호", subject="나", refs=""):
    header = "근거: "+refs+"\n" if refs else ""
    return ("@state\n"+header+"주체: "+subject+"\n관계: "+relation+
            "\n대상: "+target+"\n값: "+value+"\n\n@conclude\n다음 생각")


class PersonalStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name)/"chain.db")
        self.policy = Policy(commands=Policy().commands+("state",))
        self.chain = Chain(self.path, policy=self.policy)

    def tearDown(self):
        self.chain.close()
        self.tmp.cleanup()

    def step(self, output, **kwargs):
        return self.chain.step(ScriptedAdapter([output]), **kwargs)

    def state(self):
        return personal_state.heads(self.chain.inspect())

    def preview(self):
        return self.chain.preview()[1]["content"]

    def test_actual_next_input_and_reversal(self):
        self.step(change())
        self.assertIn('나는 "피아노"에 대해 좋아한다.', self.preview())
        self.step("@conclude\n다른 생각")
        self.assertIn('나는 "피아노"에 대해 좋아한다.', self.preview())
        self.step(change(value="부정"))
        self.assertIn("좋아하지 않는다.", self.preview())
        self.assertNotIn('나는 "피아노"에 대해 좋아한다.', self.preview())
        self.step(change(value="미형성"))
        self.assertIn("아직 기호가 형성되지 않았다.", self.preview())

    def test_fork_opposite_experience_same_input(self):
        other = Chain(":memory:", policy=self.policy)
        try:
            self.step(change())
            other.step(ScriptedAdapter([change(value="부정")]))
            self.step("@conclude\n같은 생각")
            other.step(ScriptedAdapter(["@conclude\n같은 생각"]))
            self.chain.user_event("같은 자극")
            other.user_event("같은 자극")
            self.assertIn("좋아한다.", self.preview())
            self.assertIn("좋아하지 않는다.", other.preview()[1]["content"])
        finally:
            other.close()

    def test_subjects_and_source(self):
        self.chain.user_event("나는 피아노를 가지고 있어")
        msg, offered, _, _ = self.chain._snapshot(self.chain.inspect())
        ref = next(ref for ref,row in offered.items() if row["kind"] == "user")
        self.step(change(value="있음", relation="소유", subject="사용자", refs=ref))
        self.step(change(value="없음", relation="소유"))
        self.assertIn("사용자 발화에 대한 내 해석", self.preview())
        self.assertIn("내 소유가 아니라고 인식한다", self.preview())
        self.assertEqual(len(self.state()), 2)

    def test_invalid_and_unoffered_rollback(self):
        for output in (change(value="있음"), change(refs="r999"),
                       change(subject="사용자", relation="소유", value="있음")):
            before = self.chain.inspect()
            with self.assertRaises(ChainError):
                self.step(output)
            self.assertEqual(before, self.chain.inspect())

    def test_incomplete_generation_no_effect(self):
        before = self.chain.inspect()
        with self.assertRaises(ChainError):
            self.chain.step(ScriptedAdapter([Generation(change(), False)]))
        self.assertEqual(before, self.chain.inspect())

    def test_noop_retry_and_reopen(self):
        one = self.step(change(), request_id="first")
        self.assertEqual(one,self.step(change(value="부정"),request_id="first"))
        first = self.state()
        self.step(change())
        self.assertEqual(first,self.state())
        self.chain.close()
        self.chain = Chain(self.path,policy=self.policy)
        self.assertEqual(first,self.state())
        self.assertIn("좋아한다.", self.preview())

    def test_delete_cascades_rendered_state_and_reset(self):
        self.step(change())
        key = next(iter(self.state().values()))[0]
        self.step("@conclude\n다른 생각")
        generation = self.chain.inspect()["history"][-1]
        self.assertIn(key,self.chain.inspect()["objects"][generation]["parents"])
        removed = self.chain.delete(key)
        self.assertIn(generation, removed)
        self.assertEqual(self.state(), {})
        self.chain.reset()
        self.assertNotIn(personal_state.HEADER,self.preview())

    def test_disabled_and_budget(self):
        self.step(change())
        self.chain.policy = Policy()
        self.assertNotIn(personal_state.HEADER,self.preview())
        with self.assertRaises(ChainError):
            self.step(change())
        self.chain.policy = self.policy
        for i in range(12):
            self.step(change(target="개념"+str(i)))
        rows = personal_state.project(self.chain.inspect())
        self.assertLessEqual(len(rows),personal_state.MAX_ROWS)
        self.chain.user_event("피아노")
        self.assertEqual(personal_state.project(self.chain.inspect())[0][1],
                         '나는 "피아노"에 대해 좋아한다.')
        self.assertEqual(personal_state.project(self.chain.inspect(),0),[])

    def test_combined_exposure_and_hv_preserved(self):
        self.chain.policy=Policy(commands=self.policy.commands,context_mode="conditioned",
                                 experience_mode="combined",experience_min_score=1)
        self.step(change())
        key = next(iter(self.state().values()))[0]
        self.step("@conclude\n다른 생각")
        s=self.chain.inspect()
        obj=s["objects"][s["history"][-1]]
        self.assertIn(key,obj["parents"])
        self.assertTrue(any(r["id"]==key and r["purpose"]=="personal-state"
                            for r in obj["snapshot_v1"]["visibility"]))
        self.assertIsNotNone(obj["dynamics_input"])

    def test_stale_ticket_and_atomic_mixed_command(self):
        ticket=self.chain.prepare()
        self.chain.user_event("새 입력")
        before=self.chain.inspect()
        with self.assertRaises(ChainError):
            self.chain.submit(ticket,Generation(change(),True))
        self.assertEqual(before,self.chain.inspect())
        mixed="@say\n외부 발화\n\n"+change(subject="사용자",relation="소유",value="있음")
        with self.assertRaises(ChainError):
            self.step(mixed)
        self.assertEqual(before,self.chain.inspect())
        self.assertEqual(self.chain.take_outbox(),[])

    def test_matched_projection_only_and_source_unchanged(self):
        from aram_chain.state_pair import observe_pair
        self.step(change())
        self.step("@conclude\n같은 생각")
        before = self.chain.inspect()

        class Observer:
            def encode(self, messages):
                return list(messages[1]["content"])

            def generate(self, messages):
                if personal_state.HEADER in messages[1]["content"]:
                    return Generation(change(value="부정"), True)
                return Generation("invalid", False)

        empty = Chain(":memory:", policy=self.policy)
        try:
            control = observe_pair(empty, Observer(), "같은 자극")
            self.assertFalse(control["projection_changed"])
            self.assertEqual(control["token_delta"], 0)
        finally:
            empty.close()
        report = observe_pair(self.chain, Observer(), "같은 자극")
        visible, hidden = (report["arms"][key] for key in ("visible", "hidden"))
        self.assertEqual(visible["messages"][0], hidden["messages"][0])
        block = personal_state.HEADER+'\n나는 "피아노"에 대해 좋아한다.\n\n'
        self.assertEqual(visible["messages"][1]["content"].replace(block, ""),
                         hidden["messages"][1]["content"])
        self.assertTrue(report["projection_changed"])
        self.assertEqual(report["token_delta"], len(block))
        self.assertEqual((visible["status"], hidden["status"]), ("commit", "reject"))
        self.assertEqual(visible["state"][0]["value"], "부정")
        self.assertEqual(hidden["state"][0]["value"], "긍정")
        self.assertEqual(before, self.chain.inspect())
        self.chain.stop()
        with self.assertRaisesRegex(ChainError, "operator stopped"):
            observe_pair(self.chain, Observer(), "같은 자극")

    def test_cli_local_observation_reaches_following_ticket(self):
        import contextlib
        import io
        import json
        from aram_chain.__main__ import main
        root = Path(self.tmp.name)
        db = root / "observation.db"
        answers = root / "answers.json"
        script = root / "script.json"
        answers.write_text(json.dumps({"재료는?": "종이예요"}), encoding="utf-8")
        script.write_text(json.dumps(["@ask\n재료는?\n\n@conclude\n재료를 확인하자"]), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            main(["--db",str(db),"--answers-file",str(answers),"--calls","1","--script",str(script)])
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            main(["--db",str(db),"--answers-file",str(answers),"--preview"])
        self.assertIn("종이예요", json.loads(stream.getvalue())["messages"][1]["content"])
