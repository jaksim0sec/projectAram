import unittest
from aram_runtime import Store, ScriptedAdapter, ContractError
from aram_runtime.loop import Runtime, Policy
from aram_runtime.protocol import parse_turn, messages
from aram_runtime.model_adapter import TransformersAdapter
from aram_runtime.protocol_data import example_rows
from aram_runtime.protocol_sft import encode_example


def finish(*speech, **kwargs):
    return {"route": "finish", "speech": list(speech), **kwargs}


def read(kind, **args):
    return {"route": "read", "need": {"kind": kind, **args}}


class InspectAdapter(ScriptedAdapter):
    def __init__(self, scripts):
        self.scripts = iter(scripts)
        self.bundles = []

    def generate(self, bundle):
        self.bundles.append(bundle)
        script = next(self.scripts)
        return script(bundle) if callable(script) else script


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.s = Store(":memory:")
        old = self.s.session()
        event = self.s.append(old, "user", "옛 기록")
        self.old_event = event
        self.memory = self.s.commit(old, event, self.s.revision(), [{"kind": "experience.add", "localKey": "m", "payload": {"title": "도서관", "observation": "푸른 책", "interpretation": "조용했다", "tags": []}}])[0]["id"]
        self.sid = self.s.session()

    def tearDown(self):
        self.s.close()

    def run_turn(self, scripts, *, request="도서관 기억해?", policy=Policy(), reply=True):
        event = self.s.append(self.sid, "user", request)
        adapter = InspectAdapter(scripts)
        result = Runtime(self.s, adapter, policy).run(self.sid, event, expect_reply=reply)
        return result, adapter, event

    def test_search_get_finish_actual_observations(self):
        r, a, _ = self.run_turn([read("experience.search", query="도서관"),
            lambda b: read("experience.get", ids=[b["runtime"]["observations"][0]["data"][0]["id"]]),
            lambda b: finish(b["runtime"]["observations"][-1]["data"][0]["observation"])])
        self.assertEqual((r["status"], r["calls"], r["speech"]), ("ok", 3, ["푸른 책"]))
        self.assertEqual(a.bundles[0]["runtime"]["observations"], [])
        self.assertNotIn("current_interpretation", a.bundles[1]["runtime"]["observations"][0]["data"][0])
        self.assertEqual(a.bundles[2]["runtime"]["observations"][1]["data"][0]["id"], self.memory)
        self.assertEqual([e["role"] for e in self.s.context_range(self.sid)], ["user", "assistant"])

    def test_no_early_speech_or_malformed_side_effects(self):
        for script in [read("experience.search", query="도서관") | {"speech": ["가짜 답"]}, '{"route":"finish","route":"read"}', '{"route":"finish","speech":[NaN]}', '{invalid', finish("답", actions=[])]:
            r, _, _ = self.run_turn([script])
            self.assertEqual(r["status"], "failed")
            self.assertEqual(r["speech"], [])
        self.assertTrue(all(e["role"] == "user" for e in self.s.context_range(self.sid)))

    def test_rejected_lookup_and_cross_session(self):
        r, a, _ = self.run_turn([read("context.get", ids=[self.old_event]), finish("확인할 수 없어.")])
        self.assertEqual(r["status"], "ok")
        self.assertEqual(a.bundles[1]["runtime"]["observations"][0]["status"], "rejected")
        r, a, _ = self.run_turn([read("experience.get", ids=[self.memory]), finish("후보를 먼저 찾아야 해.")])
        self.assertEqual(a.bundles[1]["runtime"]["observations"][0]["status"], "rejected")

    def test_zero_one_multiple_and_replay(self):
        r, _, _ = self.run_turn([finish("하나", "둘")])
        self.assertEqual((r["speech"], r["calls"]), (["하나", "둘"], 1))
        r, _, e = self.run_turn([finish()], reply=False)
        self.assertEqual((r["status"], r["speech"]), ("ok", []))
        self.assertEqual(Runtime(self.s, ScriptedAdapter([finish()])).run(self.sid, e, expect_reply=False)["status"], "failed")
        self.assertEqual(self.run_turn([finish()])[0]["status"], "failed")

    def test_write_receipt_and_independent_atomic_finish(self):
        m = {"kind": "experience.add", "localKey": "m", "payload": {"title": "새 기록", "observation": "새 기록", "interpretation": "관찰", "tags": []}}
        policy = Policy(allow_memory=True)
        r, a, _ = self.run_turn([{"route": "update", "mutations": [m]}, finish("저장했어")], request="새 기록", policy=policy)
        self.assertEqual((r["status"], r["calls"]), ("ok", 2))
        self.assertEqual(a.bundles[1]["runtime"]["observations"][0]["data"][0]["id"], r["receipts"][0]["id"])
        r, _, _ = self.run_turn([finish("알겠어", mutations=[m])], request="새 기록", policy=policy)
        self.assertEqual((r["status"], r["calls"]), ("ok", 1))
        count = len(self.s.search())
        invalid = {"kind": "working.patch", "localKey": "bad", "payload": {"unsupported": "새 기록"}}
        r, _, _ = self.run_turn([finish("완료", mutations=[m, invalid])], request="새 기록", policy=policy)
        self.assertEqual((r["status"], len(self.s.search()), r["speech"]), ("failed", count, []))
        self.assertEqual(self.run_turn([finish("완료", mutations=[m])], request="새 기록")[0]["status"], "failed")
        self.assertEqual(self.run_turn([finish("완료", mutations=[m])], request="다른 기록", policy=policy)[0]["status"], "failed")

    def test_limits_and_cancellation(self):
        r, _, _ = self.run_turn([read("experience.search", query="도서관")], policy=Policy(max_calls=1))
        self.assertEqual((r["status"], r["calls"], r["speech"]), ("failed", 1, []))
        r, _, _ = self.run_turn([read("experience.search", query="도서관"), read("experience.search", query="도서관")])
        self.assertEqual((r["status"], r["calls"]), ("failed", 2))
        r, _, _ = self.run_turn([finish("아주 긴 출력")], policy=Policy(output_budget=10))
        self.assertEqual(r["status"], "failed")
        event = self.s.append(self.sid, "user", "취소")
        runtime = Runtime(self.s, InspectAdapter([lambda b: (runtime.stop(), finish("늦은 응답"))[1]]))
        self.assertEqual(runtime.run(self.sid, event)["status"], "cancelled")
        self.assertEqual(self.s.context_range(self.sid)[-1]["role"], "user")

    def test_stale_output_discarded(self):
        def stale(bundle):
            self.s.append(self.sid, "user", "더 새로운 입력")
            return finish("오래된 답")
        r, _, _ = self.run_turn([stale])
        self.assertEqual((r["status"], r["speech"]), ("failed", []))

    def test_required_observation_budget(self):
        r, a, _ = self.run_turn([read("experience.search", query="도서관"), finish("응")], policy=Policy(input_budget=900, output_budget=100, total_budget=4000))
        self.assertEqual((r["status"], r["calls"]), ("failed", 1))
        self.assertEqual(r["speech"], [])

    def test_sft_seed_runtime_replayed_and_disjoint(self):
        train, val = example_rows("train"), example_rows("validation")
        self.assertGreaterEqual(len(train), 20)
        self.assertTrue(val)
        self.assertEqual(train, example_rows("train"))
        self.assertFalse({row["prompt"][1]["content"] for row in train} & {row["prompt"][1]["content"] for row in val})
        for row in train + val:
            import json
            b = json.loads(row["prompt"][1]["content"])
            self.assertEqual(row["prompt"], messages(b))
            parse_turn(row["completion"][0]["content"], expect_reply=b["runtime"]["expectReply"])

    def test_completion_only_mask_and_no_truncation(self):
        class Tokenizer:
            def apply_chat_template(self, data, *, tokenize, add_generation_prompt):
                return [1, 2, 3] if add_generation_prompt else [1, 2, 3, 4, 5]
        row = example_rows("train")[0]
        self.assertEqual(encode_example(Tokenizer(), row, 10)["labels"], [-100, -100, -100, 4, 5])
        with self.assertRaises(ContractError):
            encode_example(Tokenizer(), row, 4)

    def test_token_adapter_template_measure(self):
        class Tokenizer:
            def apply_chat_template(self, data, *, tokenize, add_generation_prompt):
                self.data = data
                return [1, 2, 3, 4]
            def encode(self, value, add_special_tokens):
                return [1, 2]
        token = Tokenizer()
        adapter = TransformersAdapter(None, token)
        b = {"core": "test"}
        self.assertEqual(adapter.measure(b), 4)
        self.assertEqual(token.data, messages(b))
        self.assertEqual(adapter.measure_output("x"), 2)


if __name__ == "__main__":
    unittest.main()
