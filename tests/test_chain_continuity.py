"""Stage 0. Scripted transport controls, never training examples."""
import json
from pathlib import Path
import unittest

from aram_chain import Chain, ChainError, Generation, Policy, COGNITION_PROFILE, successor

OWNER = Path(__file__).resolve().parents[1] / (
    "docs/training/pilot-preview/history/aram_v2_cognition_01_adjusted_fixture.json")


class Continuity(unittest.TestCase):
    def chain(self, notes=(), commands=("note", "read", "revise"), **kw):
        c = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE, commands=commands, **kw))
        self.addCleanup(c.close)
        c.seed_cognition(1, 0, notes=notes)
        return c

    def step(self, c, output, check=None):
        return c.submit(c.prepare(input_check=check), Generation(output, True), input_check=check)

    def memory(self, c):
        return c.preview()[1]["content"].split("[Memory]\n")[1]

    def test_delayed_relation_survives_competing_notes(self):
        c = self.chain()
        relation = "계속하는 행동만 보고 동기를 단정하긴 어려워"
        self.step(c, f"내 가정이 뒤집혔네\n@note\n{relation}\n\n@carry\n다른 얘기도 들어볼까?")
        self.step(c, "@note\n연습 일정\n\n@note\n연습 시간\n\n@carry\n다음엔?")
        self.assertIn(relation, c.preview()[1]["content"])
        self.step(c, "@carry\n매일 **연습**하는 걸로 **동기**를 알 수 있을까?")
        self.assertIn(relation, self.memory(c))
        self.assertNotIn("내 가정이", str(c.preview()))
        self.assertIn("연습 시간", self.memory(c))
        self.assertIn("연습 일정", self.memory(c))

    def test_slots_hold_rotate_and_deduplicate(self):
        c = self.chain([f"여행 {i}" for i in range(8)],commands=("note","read","finish"))
        self.step(c,"@note\n여행 계획\n\n@carry\n**여행**")
        first = self.memory(c)
        self.assertEqual(len(first.splitlines()[::2]),3)
        self.assertIn("여행 계획",first.splitlines()[0])
        self.step(c,"@carry\n조금 더 생각해 보자")
        self.assertEqual(self.memory(c),first)
        self.step(c,"@carry\n**전혀없는단어**")
        self.assertEqual(self.memory(c),first)
        for n in (5,7,7):
            self.step(c,"@carry\n**여행**")
            self.assertEqual(len(set(self.memory(c).split("\n\n"))),n)
        self.assertIn("여행 계획",self.memory(c))
        self.step(c,"@note\n새 메모\n\n@carry\n다음")
        self.assertIn("새 메모",self.memory(c).splitlines()[0])
        self.assertNotIn("여행 계획",self.memory(c))
        self.assertEqual(len(self.memory(c).split("\n\n")),7)
        self.step(c,"@carry\n여기까지\n\n@finish\n완료")
        self.assertTrue(c.preview(new=True)[1]["content"].endswith("[Memory]\n"))

    def test_no_synthetic_match_across_title_body(self):
        c = self.chain(["동기와 행동"])
        self.step(c, "@carry\n**행동동기**")
        self.assertEqual(self.memory(c), "")

    def test_oversize_reference_and_access_boundary(self):
        long = "동기 " + "가" * 800 + "끝부분"
        c = self.chain([long, "행동 관찰"])
        self.step(c, "@carry\n**동기**와 **행동**")
        body = c.preview()[1]["content"]
        self.assertIn("행동 관찰", self.memory(c))
        self.assertNotIn("끝부분", body)
        ref = body.split("[Note 참조]")[1].strip().split(":")[0]
        with self.assertRaises(ChainError):
            self.step(c, f"@revise\n{ref}\n제목\n무단 수정\n\n@carry\n다시")
        self.step(c, f"@read\n{ref}\n\n@carry\n확인해 볼까?")
        s = c.inspect()
        key = next(k for k,v in s["objects"].items() if v["body"] == long)
        inv = s["objects"][s["history"][-1]]
        self.assertNotIn(key, inv["context_visible_versions"])
        self.assertNotIn([key, 1], inv["cognition"]["memory"])
        self.assertIn("끝부분", c.preview()[1]["content"])
        c.delete(key)
        self.assertNotIn("끝부분", str(c.preview(resume=True)))
        for other in (self.chain([long], commands=("note",)), self.chain([long], experience_tokens=0)):
            self.step(other, "@carry\n**동기**")
            self.assertNotIn("[Note 참조]", other.preview()[1]["content"])

    def test_token_limit_and_fallback(self):
        encode = lambda messages: list(map(ord, str(messages)))
        c = self.chain(["동기 " + "나" * 300], experience_tokens=130)
        self.step(c, "@carry\n**동기**", encode)
        t = c.prepare(input_check=encode)
        self.assertIn("[Note 참조]", t.model_input()[1]["content"])
        self.assertNotIn("나"*100, t.model_input()[1]["content"])
        c.submit(t, Generation("@carry\n다음", True), input_check=encode)
        c = self.chain(["동기 " + "나"*300], experience_tokens=1)
        self.step(c, "@carry\n**동기**", encode)
        self.assertNotIn("[Note 참조]", c.prepare(input_check=encode).model_input()[1]["content"])

    def test_owner_relative_shocks(self):
        fixture = json.loads(OWNER.read_text())
        c = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE, commands=tuple(fixture["commands"])),
                  answers=fixture["answers"])
        self.addCleanup(c.close)
        c.seed_cognition(**fixture["seed"])
        counts = []
        for turn in fixture["turns"]:
            counts.append(len(list(filter(None, self.memory(c).splitlines()))))
            self.step(c, turn["output"])
        self.assertEqual(counts, [0, 2, 3, 3, 3])
        before = c.inspect()
        report = successor.shock_trace(before)
        self.assertEqual([r["q"] for r in report], [-.15,-.30,.15,.15,0,0])
        self.assertAlmostEqual(report[2]["V_after"], .000456, places=6)
        self.assertGreater(report[2]["V_after"], report[1]["V_after"])
        self.assertAlmostEqual(report[2]["H"], .645908, places=6)
        self.assertLess(successor.shock_trace(before, scale=2)[2]["V_after"], 0)
        self.assertEqual(successor.shock_trace(before, scale=0)[2]["V_after"],
                         report[0]["V_before"])
        self.assertEqual(before, c.inspect())
        with self.assertRaises(ChainError):
            successor.shock_trace(before, scale=4)

    def test_saturation_order_and_zero(self):
        c = self.chain()
        self.step(c, "q: +0.7\nq: -0.7\n@carry\n보류\nq: 0")
        rows = successor.shock_trace(c.inspect())
        self.assertTrue(rows[0]["clipped"])
        self.assertFalse(rows[1]["clipped"])
        self.assertAlmostEqual(rows[2]["goal_after"], c.tendency()["goal"])
        self.assertEqual(rows[2]["V_before"], rows[2]["V_after"])

    def test_late_recovery_requires_explicit_promotion(self):
        c = self.chain(commands=("search", "read", "note"))
        discovery = "계속한다고 해서 좋아한다는 건 아니구나"
        self.step(c, f"{discovery}\n@carry\n다른 이유를 생각해 볼까?")
        self.step(c, "@carry\n**계속한다고**")
        self.assertNotIn(discovery, str(c.preview()))
        result = self.step(c, "@search\n계속한다고\n\n@carry\n아까 어디서 헷갈렸지?")
        item = next(row for row in result["receipts"][0]["results"] if row["title"] == discovery)
        self.step(c, f"@read\n{item['ref']}\n\n@carry\n다시 읽어볼까?")
        self.assertIn(discovery, c.preview()[1]["content"])
        self.assertEqual(self.memory(c), "")
        self.step(c, f"@note\n근거: {item['ref']}\n{discovery}\n\n@carry\n**계속한다고**")
        self.assertIn(discovery, self.memory(c))

    def test_ticket_has_only_authorized_recovery_guidance(self):
        self.assertNotIn("@search", successor.manual(("note",)))
        self.assertNotIn("@read", successor.manual(("note",)))
        self.assertNotIn("-0.2", successor.manual(("note",)))
