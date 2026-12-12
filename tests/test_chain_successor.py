"""Structural acceptance through the normal cognition-v1 runtime and fixture replay."""
from dataclasses import replace
from hashlib import sha1
import json
from math import log
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from aram_chain import (
    COGNITION_PROFILE, Chain, ChainError, Generation, LocalTransformersAdapter, Policy,
    ScriptedAdapter, successor,
)
from training.aram_v2_exp1 import check_row, encode, inspect_export
from training.aram_v2_successor import replay_fixture

ORIGINAL = (Path(__file__).resolve().parents[1] /
            "docs/training/pilot-preview/history/aram_v2_cognition_scenario_01-original.json")
COMMANDS = Policy().commands + ("note", "ask")


class CodepointTokenizer:
    all_special_ids = [1]
    all_special_tokens = ["<EOS>"]
    eos_token_id = 1

    def apply_chat_template(self, messages, *, tokenize, **kwargs):
        text = "".join(f"[{m['role']}]\n{m['content']}\n" for m in messages) + "[assistant]\n"
        return self.encode(text) if tokenize else text

    def encode(self, text, **kwargs):
        return [ord(char) + 2 for char in text]

    def decode(self, ids, **kwargs):
        return "".join(chr(token - 2) for token in ids if token != self.eos_token_id)


def adapter_for_logic():
    model = SimpleNamespace(config=SimpleNamespace(max_position_embeddings=None),
                            generation_config=SimpleNamespace(eos_token_id=1))
    return LocalTransformersAdapter(model, CodepointTokenizer(), max_input_tokens=10000)


def fixture_source():
    return json.loads(Path(__file__).with_name("fixtures").joinpath("chain003-multi-turn.json").read_text())


class ChainSuccessorTests(unittest.TestCase):
    def chain(self, *, h=0, v=0, self_text="", notes=(), previous="", path=":memory:",
              answers=None, **options):
        policy = Policy(profile=COGNITION_PROFILE, commands=COMMANDS, **options)
        chain = Chain(path, policy=policy, answers={} if answers is None else answers)
        self.addCleanup(chain.close)
        chain.seed_cognition(h, v, self_text=self_text, notes=notes, previous=previous)
        return chain

    def submit(self, chain, text, **kwargs):
        return chain.submit(chain.prepare(), Generation(text, True), **kwargs)

    def generation(self, chain):
        state = chain.inspect()
        return state["objects"][state["history"][-1]]

    def memory(self, chain):
        prompt = chain.prepare().model_input()[1]["content"]
        return prompt.split("[Memory]\n", 1)[1]

    def test_actual_adapter_hv_and_ticket(self):
        adapter = adapter_for_logic()
        a = self.chain(h=.25, v=.03, previous="fixed", self_text="self")
        b = self.chain(h=-.25, v=-.03, previous="fixed", self_text="self")
        ta = a.prepare(input_check=adapter.encode)
        tb = b.prepare(input_check=adapter.encode)
        self.assertNotEqual(ta.cognition_tokens, tb.cognition_tokens)
        left, right = (t.model_input()[1]["content"].split("\n", 2) for t in (ta, tb))
        self.assertEqual(left[2], right[2])
        self.assertEqual(float(left[0][3:]), .25)
        self.assertAlmostEqual(float(right[1][3:]), -.03)
        self.assertEqual(tuple(adapter.encode(ta.model_input())), ta.cognition_tokens)
        before = a.inspect()
        with self.assertRaisesRegex(ChainError, "token ticket"):
            a.submit(replace(ta, cognition_tokens=(2,)), Generation("@carry\n계승", True),
                     input_check=adapter.encode)
        self.assertEqual(before, a.inspect())

    def test_raw_ordered_q_and_rollback(self):
        chain = self.chain()
        output = "엥?\nq: -0.20\n@carry\n문장\nq: +0.20\nq: 0"
        self.submit(chain, output)
        record = self.generation(chain)
        self.assertEqual(record["body"], output)
        events = record["cognition"]["q_events"]
        self.assertEqual([x["q"] for x in events], [-.2, .2, 0])
        self.assertEqual([output[x["start"]:x["end"]] for x in events],
                         ["q: -0.20", "q: +0.20", "q: 0"])
        self.assertAlmostEqual(chain.tendency()["V"], 0)
        for invalid in ("NaN", "Inf", "-1.001", "1e-1", "1.00000000000000001"):
            with self.subTest(q=invalid):
                before = chain.inspect()
                with self.assertRaises(ChainError):
                    self.submit(chain, f"@self\n바뀐 문서\n\n@carry\n본문\nq: {invalid}")
                self.assertEqual(before, chain.inspect())

    def test_curve_continuity_and_signs(self):
        rate = log(2) / 4
        for sign in (1, -1):
            for q, expected_goal in ((0, .85), (-.125, .75), (-.50, .45), (.125, .95), (1, 1)):
                with self.subTest(sign=sign, q=q):
                    chain = self.chain(h=sign * .6, v=sign * .25 * rate)
                    self.submit(chain, f"@carry\n본문\nq: {sign*q:+.3f}")
                    p = chain.tendency()
                    expected_h = sign * (.85 - .25 * 2 ** (-.25))
                    self.assertAlmostEqual(p["H"], expected_h)
                    self.assertAlmostEqual(p["goal"], sign * expected_goal)
                    self.assertAlmostEqual(p["V"], (sign * expected_goal - expected_h) * rate)
                    epsilon = .0001
                    h0 = successor.evaluate(expected_h, p["goal"], .5-epsilon)[0]
                    h1 = successor.evaluate(expected_h, p["goal"], .5+epsilon)[0]
                    derivative = successor.evaluate(expected_h, p["goal"], .5)[1]
                    self.assertAlmostEqual((h1-h0)/(2*epsilon), derivative, places=8)
                    self.submit(chain, "@carry\n평가 없이 이어가")
                    self.assertAlmostEqual(chain.tendency()["H"],
                                           p["goal"] + (expected_h-p["goal"]) * 2 ** (-.25))
        chain = self.chain(h=.6, v=.25 * rate, kappa_negative=2)
        self.submit(chain, "@carry\n본문\nq: -0.125")
        self.assertAlmostEqual(chain.tendency()["goal"], .65)
        with self.assertRaisesRegex(ChainError, "inconsistent"):
            self.chain(h=.6, v=.1)

    def test_replay_q_exactly_once(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "state.sqlite"
            first = self.chain(path=path)
            adapter = ScriptedAdapter(["@carry\n본문\nq: +0.25\nq: -0.10"])
            with patch("aram_chain.appraisal.after_commit") as scorer:
                saved = first.step(adapter, request_id="only-once")
                scorer.assert_not_called()
            before, projection = first.inspect(), first.tendency()
            first.close()
            with self.assertRaisesRegex(ChainError, "profile"):
                Chain(path)
            reopened = Chain(path, policy=first.policy, answers={})
            self.addCleanup(reopened.close)
            self.assertEqual(reopened.step(ScriptedAdapter([]), request_id="only-once"), saved)
            self.assertEqual(reopened.inspect(), before)
            self.assertEqual(reopened.tendency(), projection)
            with self.assertRaisesRegex(ChainError, "legacy appraisal"):
                reopened.record_assessment("1", 1, "1", 0, "test")

    def test_self_replacement_and_version_conflict(self):
        chain = self.chain(self_text="특성 A와 B")
        stale = chain.prepare()
        self.submit(chain, "@self\n특성 A와 C\n\n@carry\n고친 생각")
        prompt = chain.preview()[1]["content"]
        self.assertEqual(prompt.count("특성 A와 C"), 1)
        self.assertNotIn("특성 A와 B", prompt)
        docs = [o for o in chain.inspect()["objects"].values() if o["kind"] == "self_document"]
        self.assertEqual([(o["body"], o["version"], o["active"]) for o in docs],
                         [("특성 A와 B", 1, False), ("특성 A와 C", 2, True)])
        with self.assertRaisesRegex(ChainError, "stale"):
            chain.submit(stale, Generation("@carry\n오래된 턴", True))
        before = chain.inspect()
        with self.assertRaisesRegex(ChainError, "duplicate self"):
            self.submit(chain, "@self\n첫 문서\n\n@self\n두 번째 문서\n\n@carry\n본문")
        self.assertEqual(before, chain.inspect())

    def test_registered_note_lifecycle(self):
        chain = self.chain()
        self.submit(chain, "@note\n북극성은 방향을 찾는 단서야\n\n@carry\n**북극성**을 보자\n다른 생각")
        p = self.generation(chain)
        note_key = next(k for k, o in chain.inspect()["objects"].items() if o["kind"] == "registered_note")
        self.assertNotIn("다른 생각", self.memory(chain))
        ref = self.memory(chain).split(":", 1)[0]
        self.submit(chain, f"@carry\n**북극성** 원문 읽기\n\n@read\n{ref}")
        self.submit(chain, f"@revise\n{ref}\n북극성 메모\n북극성은 북쪽을 가리키는 단서야\n\n"
                           "@carry\n**북극성** 살펴보기")
        note = chain.inspect()["objects"][note_key]
        self.assertEqual((note["version"], note["versions"][0]["version"]), (2, 1))
        self.assertIn("북극성은 북쪽", self.memory(chain))
        self.assertNotIn("방향을 찾는", self.memory(chain))
        chain.delete(note_key)
        self.assertNotIn(note_key, chain.inspect()["objects"])
        self.assertNotIn("북극성은 북쪽", chain.preview(resume=True)[1]["content"])
        self.assertIn("다른 생각", p["body"])

    def test_korean_emphasis_and_quoted_literals(self):
        chain = self.chain(notes=["좋아하는 것은 소중해", "인용", "코드", "단서", "실행"])
        self.submit(chain, "@carry\n**좋아하는 것** **좋아하는 것**\n> **인용**\n"
                           "`**코드**`\n**닫히지 않음\n\\**실행**\n\n@note\n**단서**")
        self.assertEqual(self.generation(chain)["cognition"]["cues"], ["좋아하는것"])
        self.assertIn("좋아하는 것은 소중해", self.memory(chain))
        self.assertEqual(len(self.memory(chain).split("\n\n")), 2)
        self.assertIn("**단서**", self.memory(chain))

    def test_note_count_budget_and_display_order(self):
        notes = tuple(f"환경보호정책 메모 {index}" for index in range(4))
        for h, count in ((-1, 4), (0, 3), (1, 2)):
            with self.subTest(h=h):
                chain = self.chain(h=h, notes=notes)
                self.submit(chain, "@carry\n**환경보호정책**")
                memory = self.memory(chain)
                self.assertEqual(len(memory.split("\n\n")), count)
                self.assertLess(memory.index("메모 3"), memory.index("메모 2"))
        chain = self.chain(notes=("환경보호정책 상세", "환경보호정 기준", "무관"))
        self.submit(chain, "@carry\n**환경보호정책**")
        self.assertLess(self.memory(chain).index("환경보호정 기준"), self.memory(chain).index("환경보호정책 상세"))
        chain = self.chain(notes=notes, experience_tokens=1)
        self.submit(chain, "@carry\n**환경보호정책**")
        adapter = adapter_for_logic()
        text = chain.prepare(input_check=adapter.encode).model_input()[1]["content"]
        self.assertEqual(text.split("[Memory]\n", 1)[1], "")
        self.assertIn("**환경보호정책**", text)

    def test_slots_persist_across_restart_and_budget_pressure(self):
        with TemporaryDirectory() as d:
            path = str(Path(d)/"slots.db")
            policy = Policy(profile=COGNITION_PROFILE,commands=("note",),experience_tokens=1)
            chain = Chain(path,policy=policy)
            try:
                chain.seed_cognition(0,0)
                self.submit(chain,"@note\n어제 맡은 일\n\n@carry\n마무리하자")
                encode = adapter_for_logic().encode
                ticket = chain.prepare(input_check=encode)
                self.assertNotIn("어제 맡은 일",ticket.model_input()[1]["content"])
                chain.submit(ticket,Generation("@carry\n잠깐",True),input_check=encode)
                event = self.generation(chain)["cognition"]
                self.assertEqual(len(event["slots"]),1)
                self.assertEqual(event["memory"],[])
            finally:
                chain.close()
            chain = Chain(path,policy=policy)
            try:
                self.assertIn("어제 맡은 일",self.memory(chain))
            finally:
                chain.close()

    def test_note_exposure_does_not_lock_selection(self):
        chain = self.chain(h=1, notes=["개념 A", "개념 B", "개념 C", "개념 D", "무관"])
        self.submit(chain, "@carry\n**개념**")
        self.assertIn("개념 D", self.memory(chain))
        self.submit(chain, "@carry\n**개념**")
        memory = self.memory(chain)
        self.assertIn("개념 A", memory)
        self.assertIn("개념 B", memory)
        self.assertIn("개념 D", memory)
        self.assertLess(memory.index("개념 B"), memory.index("개념 D"))
        self.assertNotIn("무관", memory)

    def test_locked_fixture_carry(self):
        data = ORIGINAL.read_bytes()
        self.assertEqual(sha1(f"blob {len(data)}\0".encode() + data).hexdigest(),
                         "528ef52342d2c482b1a26f2ea77f8ffc703b4cfd")
        turns = json.loads(data)["turns"]
        chain = self.chain(h=.55, v=.06, previous="유효한 독립 시드")
        for turn, following in zip(turns, turns[1:]):
            result = self.submit(chain, turn["output"])
            self.assertEqual(result["carry"], following["input"]["previous_thought"])
            prior = chain.preview()[1]["content"].split("[Previous Thought]\n", 1)[1]
            self.assertTrue(prior.startswith(result["carry"] + "\n\n[Inception]"))

    def test_control_order_eof_and_lifecycle(self):
        chain = self.chain()
        for output in ("본문", "@carry\n@ask\n무엇?", "@carry\n본문\n@carry",
                       "@carry\n본문\n@unknown\n명령", "@carry\n본문\n@ask\n질문\n\n@park\n나중에"):
            before = chain.inspect()
            with self.subTest(output=output), self.assertRaises(ChainError):
                self.submit(chain, output)
            self.assertEqual(chain.inspect(), before)
        ticket = chain.prepare()
        with self.assertRaisesRegex(ChainError, "incomplete"):
            chain.submit(ticket, Generation("@carry\n본문\n@ask\n질문", False))
        result = self.submit(chain, "@carry\n\\@literal\nq: 0\n\n@say\n전할 말\n\n@ask\n질문")
        self.assertEqual(result["carry"], "\\@literal")
        self.assertEqual([r["action"] for r in result["receipts"]], ["say", "ask"])
        self.assertEqual(self.generation(chain)["cognition"]["order"],
                         [ ["note", 0], ["q", 0], ["action", 0], ["action", 1] ])
        self.assertEqual(self.submit(chain, "@carry\n본문\n\n@park\n나중에")["lifecycle"], "parked")
        with self.assertRaisesRegex(ChainError, "lifecycle"):
            chain.prepare()
        chain.submit(chain.prepare(resume=True), Generation("@carry\n재개\n\n@finish\n완료", True))
        prepared = chain.prepare(new=True)
        self.assertEqual(prepared.tendency, (0, 0))
        self.assertIn("[Previous Thought]\n\n\n[Inception]", prepared.model_input()[1]["content"])
        self.assertEqual(chain.run(ScriptedAdapter(["@carry\n새 흐름"]), new=True, max_calls=1)[0]["carry"],
                         "새 흐름")

    def test_no_user_event_can_continue(self):
        chain = self.chain()
        adapter = ScriptedAdapter(["@carry\n**없는 개념**", "@carry\n더 생각하자"])
        self.assertEqual(len(chain.run(adapter, max_calls=2)), 2)
        self.assertIn("[Inception]\n\n\n[Self]", adapter.inputs[1][1]["content"])
        self.assertIn("[Previous Thought]\n**없는 개념**", adapter.inputs[1][1]["content"])
        self.assertTrue(adapter.inputs[1][1]["content"].endswith("[Memory]\n"))

    def test_receipts_and_actor_identity(self):
        chain = self.chain(answers={"질문?": "그 표현은 아직도 모호해."})
        chain.material("문서", "이것은 실제 자료 본문이다")
        chain.user_event("너가 멈추는 거야.")
        p = chain.preview()[1]["content"]
        self.assertIn('[상대] r2: "너가 멈추는 거야."', p)
        self.assertNotIn("그 표현은 아직도 모호해", p)
        self.assertNotIn("실제 자료 본문", p)
        result = self.submit(chain, "@carry\n무슨 뜻일까\n\n@read\nr1\n\n@ask\n질문?")
        self.assertEqual([r["status"] for r in result["receipts"]], ["ok", "ok"])
        following = chain.preview()[1]["content"]
        self.assertIn('[나] 내 요청 @ask "질문?"', following)
        self.assertIn("[상대] ", following)
        self.assertIn("그 표현은 아직도 모호해", following)
        self.assertIn("실제 자료 본문", following)
        self.assertEqual(self.submit(chain, "@carry\n더 이해해 보자\n\n@ask\n미응답?")["receipts"][0]["status"],
                         "no_answer")

    def test_transaction_rights_restart_reset_and_delete(self):
        chain = self.chain(previous="초기")
        ticket = chain.prepare()
        chain.user_event("중간 이벤트")
        with self.assertRaisesRegex(ChainError, "stale"):
            chain.submit(ticket, Generation("@carry\n시도", True))
        before = chain.inspect()

        def budget(messages):
            if "계승 불가" in messages[1]["content"]:
                raise ChainError("input token budget exceeded")
            return [7]

        with self.assertRaisesRegex(ChainError, "budget"):
            chain.submit(chain.prepare(input_check=budget),
                         Generation("@note\n문서\n\n@carry\n계승 불가", True), input_check=budget)
        self.assertEqual(chain.inspect(), before)
        self.submit(chain, "@carry\n성공\nq: +.5", request_id="one")
        current = chain.inspect()
        chain.delete(current["history"][-1])
        with self.assertRaisesRegex(ChainError, "invalidated"):
            chain.step(ScriptedAdapter([]), request_id="one")
        chain.reset()
        self.assertEqual(chain.tendency()["H"], 0)
        self.assertEqual(chain.inspect()["objects"], {})
        ticket = chain.prepare()
        chain.stop()
        with self.assertRaisesRegex(ChainError, "stopped"):
            chain.submit(ticket, Generation("@carry\n중지된 실행", True))
        other = self.chain()

        def stop_mid_generation(messages):
            other.stop()
            return Generation("@note\n남기면 안 되는 내용\n\n@carry\n중지", True)

        before = other.inspect()
        with self.assertRaisesRegex(ChainError, "stopped"):
            other.step(SimpleNamespace(generate=stop_mid_generation))
        self.assertEqual(before, other.inspect())
        bounded = self.chain()
        for index in range(25):
            bounded.user_event(f"외부 발화 {index}")
        with self.assertRaisesRegex(ChainError, "required references exceed budget"):
            bounded.prepare()

    def test_replay_to_completion_only_encoding(self):
        adapter = adapter_for_logic()
        entries = replay_fixture(fixture_source(), adapter)
        self.assertEqual(entries, replay_fixture(fixture_source(), adapter))
        self.assertIn("목적이 달라지면 기준도 달라져.", entries[2]["row"]["messages"][1]["content"])
        self.assertIn("목적에 맞춰 범주를 나누는 기준", entries[3]["row"]["messages"][1]["content"])
        for entry in entries:
            row = entry["row"]
            prefix = adapter.encode(row["messages"])
            batch = encode(adapter, row, 4096, fixture=True)
            self.assertEqual(batch["input_ids"][:len(prefix)], prefix)
            self.assertEqual(batch["labels"][:len(prefix)], [-100] * len(prefix))
            self.assertEqual(adapter.decode_generated(batch["labels"][len(prefix):]), Generation(row["target"], True))
            with self.assertRaisesRegex(ChainError, "unreviewed"):
                check_row(row)

    def test_manifest_and_trained_loader_incompatibility(self):
        adapter = adapter_for_logic()
        row = replay_fixture(fixture_source(), adapter)[0]["row"]
        with self.assertRaisesRegex(ChainError, "encoding version"):
            check_row(row | {"encoding": "incompatible"}, fixture=True)
        with self.assertRaisesRegex(ChainError, "unknown role"):
            check_row(row | {"role": "appraisal"}, fixture=True)
        bad = [row["messages"][0], {"role": "user", "content": "H: nan\nV: 0\n[Self]"}]
        with self.assertRaisesRegex(ChainError, "invalid cognition H/V"):
            check_row(row | {"messages": bad}, fixture=True)
        with self.assertRaisesRegex(ChainError, "encoding version"):
            inspect_export(Path("."), {"profile": COGNITION_PROFILE, "encoding": "legacy"}, adapter, 4096)
        self.assertEqual(Policy().profile, "legacy")
        legacy = Chain(":memory:")
        self.addCleanup(legacy.close)
        self.assertEqual(legacy.step(ScriptedAdapter(["@conclude\nold"]))["conclude"], "old")


if __name__ == "__main__":
    unittest.main()
