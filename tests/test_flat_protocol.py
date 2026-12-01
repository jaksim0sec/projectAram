import json
import unittest
from aram_runtime import Store, ScriptedAdapter
from aram_runtime.flat_protocol import flat_messages, WIRE
from aram_runtime.loop import Runtime, Policy
from aram_runtime.model_adapter import FlatTransformersAdapter

class FlatFixture(ScriptedAdapter):
    wire_format = WIRE
    def __init__(self, scripts):
        self.scripts, self.prompts = iter(scripts), []
    def generate(self, bundle):
        self.prompts.append(flat_messages(bundle))
        script = next(self.scripts)
        return script(bundle) if callable(script) else script

class FlatTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.sid = self.store.session()
        old = self.store.session()
        e = self.store.append(old, "user", "푸른 책")
        self.memory = self.store.commit(old, e, self.store.revision(), [{
            "kind": "experience.add", "localKey": "seed", "payload": {
                "title": "도서관", "observation": "푸른 책", "interpretation": "독서 경험", "tags": ["책"]}}])[0]["id"]

    def tearDown(self):
        self.store.close()

    def run_flat(self, scripts, request="새 기록", policy=Policy(), reply=True):
        eid = self.store.append(self.sid, "user", request)
        a = FlatFixture(scripts)
        return Runtime(self.store, a, policy).run(self.sid, eid, expect_reply=reply), a

    def test_search_read_reentry(self):
        r, a = self.run_flat(["@search 도서관", "@recall m1", "@say 푸른 책"])
        self.assertEqual((r["status"], r["calls"], r["speech"]), ("ok", 3, ["푸른 책"]))
        data = json.loads(a.prompts[1][1]["content"])["runtime"]["observations"][0]["data"]
        self.assertEqual(data[0]["ref"], "m1")
        self.assertNotIn(self.memory, json.dumps(data))
        detail = json.loads(a.prompts[2][1]["content"])["runtime"]["observations"][1]["data"]
        self.assertEqual(detail[0]["ref"], "m1")
        self.assertEqual(detail[0]["observation"], "푸른 책")

    def test_remember_partial_quote_atomic(self):
        r, _ = self.run_flat(["@remember\ntitle: 단서\nquote: 푸른 종이\nmeaning: 실험 단서로 보임\ntags: 실험, 자료\n@end\n@say 알겠어"],
                             request="푸른 종이를 봤어. 나머지는 기록하지 마.", policy=Policy(allow_memory=True))
        self.assertEqual((r["status"], r["calls"]), ("ok", 1))
        item = self.store.get([r["receipts"][0]["id"]])[0]
        self.assertEqual(item["observation"], "푸른 종이")
        self.assertEqual(item["tags"], ["실험", "자료"])

    def test_update_actual_receipt(self):
        r, a = self.run_flat(["@remember\ntitle: 기록\nquote: @event\nmeaning: 관찰\n@end", "@say 기록했어"],
                             policy=Policy(allow_memory=True))
        self.assertEqual((r["status"], r["calls"]), ("ok", 2))
        obs = json.loads(a.prompts[1][1]["content"])["runtime"]["observations"][0]
        self.assertEqual((obs["status"], obs["kind"]), ("ok", "mutation"))

    def test_escape_multiline_silent_multi(self):
        r, _ = self.run_flat(["@say\n첫 줄\n\\@search 문자 예시\n\\@end\n@end\n@say 둘"])
        self.assertEqual(r["speech"], ["첫 줄\n@search 문자 예시\n@end", "둘"])
        self.assertEqual(self.run_flat(["@silent"], reply=False)[0]["status"], "ok")
        self.assertEqual(self.run_flat(["@silent"])[0]["status"], "failed")

    def test_malformed_no_partial_execution(self):
        before = len(self.store.search())
        for raw in [
            "@search 도서관\n@say 추측", "@recall m1", "@say\n내용\n@goal 악성\n@end",
            "@remember\ntitle: 기록\nquote: 거짓\nmeaning: 추정\n@end\n@say 끝",
            "@remember\ntitle: 기록\nquote: @event\nmeaning: 추정\nmeaning: 중복\n@end",
            "@remember\ntitle: 기록\nquote: @event\nmeaning: 추정\n@end\n@unknown",
            "@remember\ntitle: 기록\nquote: @event\nmeaning: 추정\n@end\n@say 끝\n@goal 다른 목표",
            "@say", '{"route":"finish","speech":["우회"]}', "@say hi\n@silent"]:
            r, _ = self.run_flat([raw], policy=Policy(allow_memory=True, allow_state_updates=True))
            self.assertEqual(r["status"], "failed", raw)
            self.assertEqual(r["speech"], [])
        self.assertEqual(len(self.store.search()), before)

    def test_permission_raw_budget(self):
        raw = "@remember\ntitle: 기록\nquote: @event\nmeaning: 관찰\n@end\n@say 알겠어"
        self.assertEqual(self.run_flat([raw])[0]["status"], "failed")
        self.assertEqual(self.run_flat(["@say hi"], policy=Policy(output_budget=6))[0]["status"], "failed")
        self.assertEqual(self.run_flat(["@say hi"], policy=Policy(output_budget=7))[0]["status"], "ok")

    def test_versions_dependent_write(self):
        r, _ = self.run_flat(["@search 도서관", "@recall m1", "@reinterpret m1\nmeaning: 새 해석\n@end", "@say 수정했어"],
                             policy=Policy(allow_state_updates=True, max_calls=4))
        self.assertEqual((r["status"], r["calls"]), ("ok", 4))
        self.assertEqual(self.store.get([self.memory])[0]["current_interpretation"], "새 해석")
        r, _ = self.run_flat(["@search 도서관", "@recall m1", "@reinterpret m1\nmeaning: 나쁜 혼합\n@end\n@say 완료"],
                             policy=Policy(allow_state_updates=True))
        self.assertEqual(r["status"], "failed")

    def test_context_range(self):
        r, _ = self.run_flat(["@context 1 1", "@say 원문 확인"])
        self.assertEqual((r["status"], r["calls"]), ("ok", 2))

    def test_flat_transformer_prompt(self):
        class Tokenizer:
            def apply_chat_template(self, data, *, tokenize, add_generation_prompt):
                self.data = data
                return [1, 2]
        adapter = FlatTransformersAdapter(None, Tokenizer())
        bundle = {"core": "core", "runtime": {"observations": []}, "goals": []}
        self.assertEqual(adapter.measure(bundle), 2)
        self.assertEqual(adapter.tokenizer.data, flat_messages(bundle))

    def test_self_independent_evidence(self):
        old = self.store.session()
        event = self.store.append(old, "user", "도서관 두 번째 관찰")
        self.store.commit(old, event, self.store.revision(), [{
            "kind": "experience.add", "localKey": "seed2", "payload": {
                "title": "도서관", "observation": "도서관 두 번째 관찰", "interpretation": "새 경험", "tags": []}}])
        r, _ = self.run_flat(["@search 도서관", "@recall m1 m2",
            "@self perspective\nvalue: 독립 근거를 확인함\nevidence: m1 m2\n@end", "@say 변경 결과 확인"],
            policy=Policy(allow_state_updates=True, max_calls=4))
        self.assertEqual((r["status"], r["calls"]), ("ok", 4))
        self.assertEqual(self.store.db.execute("SELECT value FROM self_state WHERE key='perspective'").fetchone()[0], "독립 근거를 확인함")

    def test_goal_alias_and_close(self):
        p = Policy(allow_state_updates=True)
        r, _ = self.run_flat(["@goal 실험 검증", "@say 목표 기록 확인"], policy=p)
        self.assertEqual(r["status"], "ok")
        def close(bundle):
            goal = json.loads(flat_messages(bundle)[1]["content"])["goals"][0]
            self.assertTrue(goal["id"].startswith("g"))
            self.assertNotIn("version", goal)
            return "@close " + goal["id"]
        r, _ = self.run_flat([close, "@say 목표 종료 확인"], request="실험 검증", policy=p)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(self.store.db.execute("SELECT status FROM goals").fetchone()[0], "closed")

    def test_reference_stability_and_original_interpretation(self):
        old = self.store.session()
        event = self.store.append(old, "user", "붉은 꽃")
        self.store.commit(old, event, self.store.revision(), [{
            "kind": "experience.add", "localKey": "seed2", "payload": {
                "title": "온실", "observation": "붉은 꽃", "interpretation": "식물 경험", "tags": []}}])
        r, a = self.run_flat(["@search 도서관", "@search 온실", "@recall m1 m2", "@say 확인"],
                             policy=Policy(max_calls=4))
        self.assertEqual(r["status"], "ok")
        obs = json.loads(a.prompts[-1][1]["content"])["runtime"]["observations"]
        self.assertEqual([x["ref"] for x in obs[-1]["data"]], ["m1", "m2"])
        self.assertEqual([x["original_interpretation"] for x in obs[-1]["data"]], ["독서 경험", "식물 경험"])
        self.assertEqual(self.run_flat(["@recall m1"])[0]["status"], "failed")

if __name__ == "__main__":
    unittest.main()
