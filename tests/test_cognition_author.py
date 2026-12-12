"""Structural authoring controls. Never promoted as training data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aram_chain import COGNITION_PROFILE, Chain, ChainError, Generation, Policy
from training.aram_v2_author import COMMANDS, draft, orders


def blank():
    return dict(slot="B1", seed=dict(h=0, v=0, self_text="난 아람이야\n말의 어원이 궁금해"),
                answers=None, turns=[{}])


def complete(source, adapter, output, purpose="supervised", impact=()):
    ticket = draft(source, adapter)["next_ticket"]
    source["turns"][-1].update(output=output, purpose=purpose, impact=list(impact),
                               ticket_sha256=ticket["ticket_sha256"])
    if purpose == "supervised":
        return draft(source, adapter)


def pinned_control(adapter):
    source = blank()
    complete(source, adapter, "@carry\n새 이름이 좀 더 마음에 드는데?", "context_only")
    source["turns"].append({})
    complete(source, adapter, "q: +0.20\n@self\n이제 난 이음이야\n말의 어원이 궁금해\n\n@carry\n한번 써 볼까?",
             impact=["salient"])
    source["turns"].append({"user": "어떻게 부르면 돼?"})
    result = complete(source, adapter, "@say\n이음이라고 불러 줘!\n\n@carry\n이름을 정했어")
    assert result["supervised_indices"] == [1,2] and result["status"] == "pending_review"
    assert not result["training_authorized"] and result["evidence"][2]["target_tokens"] > 1
    system, user = result["evidence"][2]["messages"]
    assert "나는 아람이다." not in system["content"] and "@word" not in system["content"]
    assert "이제 난 이음이야\n말의 어원이 궁금해" in user["content"]
    assert result["order"]["failure"] not in str(result["evidence"])
    assert result["evidence"][2]["outbox"][0]["status"] == "queued"
    return result


class Authoring(unittest.TestCase):
    def setUp(self):
        from test_chain_successor import adapter_for_logic
        self.adapter = adapter_for_logic()

    def test_replay_and_orders(self):
        self.assertEqual(len(orders()), 10)
        result = pinned_control(self.adapter)
        self.assertAlmostEqual(result["evidence"][1]["shocks"][0]["delta_H4"], .08)
        for slot in orders():
            source = blank()
            source["slot"] = slot
            self.assertEqual(draft(source,self.adapter)["status"], "writing")

    def test_stale_and_unreviewed(self):
        s = blank()
        complete(s,self.adapter,"@carry\n잠깐만")
        for key, value in (("slot","B2"),("slot","missing"),("seed",dict(h=.3,v=0)),("review","accepted")):
            with self.assertRaises(ChainError):
                draft(dict(s,**{key:value}),self.adapter)
        s["turns"][0]["purpose"] = "context_only"
        with self.assertRaisesRegex(ChainError,"missing supervised"):
            draft(s,self.adapter)

    def test_local_impact_versus_endpoint(self):
        for q, intent, expected in ((".01","salient","revise"),(".01","subtle","pending_review"),
                                    (".2","salient","pending_review")):
            s = blank()
            result = complete(s,self.adapter,f"q: -{q}\nq: +{q}\n@carry\n조금 더 볼까?",impact=[intent]*2)
            self.assertEqual(result["status"],expected)
            self.assertAlmostEqual(result["evidence"][0]["after"]["V"],0)
        s = blank()
        s["seed"]["h"]=1
        self.assertEqual(complete(s,self.adapter,"q: +1\n@carry\n음",impact=["salient"])["status"],"revise")
        with self.assertRaises(ChainError):
            complete(blank(),self.adapter,"q: -0.1\n@carry\n음")

    def test_no_legacy_commands_and_body_only_revision(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"chain.db"
            policy = Policy(profile=COGNITION_PROFILE,commands=COMMANDS)
            c = Chain(path, policy=policy)
            self.addCleanup(c.close)
            def step(output):
                return c.submit(c.prepare(),Generation(output,True))
            for command in ("word","remember"):
                with self.assertRaises(ChainError):
                    step(f"@{command}\n제목\n본문\n\n@carry\n계속")
            step("@note\n좋아하는 건 계속하고 싶은 걸까?\n\n@carry\n**좋아하는**")
            ref = c.preview()[1]["content"].split("[Memory]\n")[1].split(":")[0]
            with self.assertRaises(ChainError):
                step(f"@revise\n{ref}\n새 내용\n\n@carry\n계속")
            step(f"@read\n{ref}\n\n@carry\n다시 보자")
            step(f"@revise\n{ref}\n좋아하는 마음은 좀 더 생각해 봐야겠어\n\n@carry\n**좋아하는**")
            body = c.preview()[1]["content"].split("[Memory]\n")[1]
            self.assertEqual(body,f"{ref}: 좋아하는 마음은 좀 더 생각해 봐야겠어")

    def test_receipt_and_delivery(self):
        s = blank()
        s["answers"]={"그건 별명이야?":"응 별명이야"}
        first=complete(s,self.adapter,"@carry\n물어봐야지\n\n@ask\n그건 별명이야?")
        self.assertNotIn("응 별명이야",str(first["evidence"][0]["messages"]))
        s["turns"].append({"user":"무슨 말이야?"})
        second=complete(s,self.adapter,"@say\n별명이래\n\n@carry\n그렇구나")["evidence"][1]
        self.assertIn("응 별명이야",str(second["messages"]))
        s["turns"].append(dict(ack_users=second["pending"],ack_speech=[second["outbox"][0]["id"]]))
        ticket=draft(s,self.adapter)["next_ticket"]
        self.assertFalse(ticket["pending"])
        self.assertEqual(ticket["outbox"][0]["status"],"operator-confirmed")

    def test_text_stage_and_tokenizer_replay(self):
        s = blank()
        first = complete(s, None, "q: -0.01\n@carry\n음", impact=["salient"])
        self.assertEqual(first["status"], "revise")
        event = first["evidence"][0]["shocks"][0]
        self.assertEqual(event["suggested_q"], -.125)
        s["turns"].append({})
        complete(s,None,"@carry\n다시 볼까?")
        s["turns"][0]["output"] = "q: -0.125\n@carry\n음"
        with self.assertRaisesRegex(ChainError, "stale target"):
            draft(s,self.adapter)
        s["turns"].pop()
        self.assertEqual(draft(s)["status"], "needs_tokenizer")
        self.assertEqual(draft(s,self.adapter)["status"], "pending_review")

    def test_batch_replays_and_rejects_duplicates(self):
        from training.aram_v2_author import check_batch
        sources = []
        for i, slot in enumerate(orders()):
            s = blank()
            s["slot"] = slot
            s["seed"]["previous"] = f"검사용 이전 입력 {i}"
            complete(s, None, "@carry\n생각해 볼까?")
            sources.append(s)
        result = check_batch(sources, self.adapter)
        self.assertEqual(result["supervised_calls"], 10)
        self.assertFalse(result["training_authorized"])
        with self.assertRaisesRegex(ChainError, "assigned history"):
            check_batch(sources[1:], self.adapter)
        last = blank()
        last["slot"] = sources[-1]["slot"]
        last["seed"] = sources[0]["seed"]
        complete(last,None,"@carry\n생각해 볼까?")
        with self.assertRaisesRegex(ChainError, "duplicate supervision"):
            check_batch(sources[:-1]+[last], self.adapter)
