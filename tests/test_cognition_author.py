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
    assert "[상대] " in user["content"]
    assert "이제 난 이음이야\n말의 어원이 궁금해" in user["content"]
    assert result["order"]["failure"] not in str(result["evidence"])
    assert result["evidence"][2]["outbox"][0]["status"] == "queued"
    return result


def flow_source(assignment, index):
    """Mechanical coverage probe, not a semantic example or dataset."""
    s = blank()
    s["slot"] = assignment["id"]
    s["seed"]["previous"] = f"검사용 이전 입력 {index}"
    flow = assignment["flow"]
    if flow in ("exchange","interlude"):
        s["turns"][0].update(user="앞에 붙인 이름은 빼 줄래?",speech=["dialogue"])
        result = complete(s,None,f"@say\n응, 뺐어\n\n@carry\n{index}번째 줄을 다시 보자")
        if flow == "exchange":
            return s
        row = result["evidence"][0]
        s["turns"].append(dict(ack_users=row["pending"], ack_speech=[row["outbox"][0]["id"]]))
    if assignment["id"] in ("A1","D1"):
        s["turns"][-1]["speech"] = ["self_talk"]
        complete(s,None,f"@say\n아 이거였구나!\n\n@carry\n{index}번째 문장도 볼까?")
    else:
        complete(s,None,f"@carry\n{index}번째 문장도 볼까?")
    if flow in ("solo","interlude"):
        s["turns"].append({})
        complete(s,None,"@carry\n어디서부터 달라진 거지?")
    return s


def pilot_control(family="T12"):
    """Artificial ticket fixtures for structural checks only."""
    sources = []
    for letter in "ABCDE":
        key = family + letter
        slot = orders("pilot")[key]
        m = slot["match"] or {}
        s = dict(slot=key, seed=dict(h=m.get("h",0), v=m.get("v",0),
                 previous="같은 시작" if m else f"{key} 첫 입력"), answers=None, turns=[{}])
        if m:
            s["move"] = dict(kind="compare",quote="다른 이유")
        complete(s,None,f"@carry\n다른 이유도 있을까? {letter}")
        if letter=="C":
            s["turns"].append({})
            complete(s,None,"@carry\n다른 이유가 있었는지 앞뒤를 좀 더 볼까")
        s["turns"].append({})
        decision = f"검사 결과 {letter}"
        if slot["link_required"]:
            s["link"] = {"from":0,"to":len(s["turns"])-1,"bridge":"다른 이유","decision":decision}
        complete(s,None,"@carry\n"+decision)
        sources.append(s)
    return sources


def identity_control(adapter):
    from training.aram_v2_author import check_batch, curriculum
    sources = []
    for k,slot in orders("identity").items():
        op = slot["opening"]
        s = dict(slot=k, seed=op["seed"], answers=None, turns=[dict(user=op["user"])])
        complete(s,None,"@carry\n어느 쪽 얘기지?")
        sources.append(s)
    for axis,pairs in curriculum.IDENTITY_PAIRS.items():
        for a,b in pairs:
            x,y = (dict(t["seed"],user=t["turns"][0]["user"]) for t in (sources[a-1],sources[b-1]))
            assert [k for k in x if x[k]!=y[k]] == [axis]
    result = check_batch(sources,adapter)
    for r in result["reports"]:
        body = r["evidence"][0]["messages"][1]["content"]
        assert r["order"]["opening"]["seed"]["self_text"] in body
        assert r["order"]["review_probe"] not in body
    return result


class Authoring(unittest.TestCase):
    def test_identity(self):
        report = identity_control(self.adapter)
        self.assertEqual(len(report["identity_comparisons"]),15)
        audit = report["shortcut_review"]
        self.assertEqual(len(audit["repeated_body"][0]),20)
        self.assertIn("unknown_writer",audit["flags"])
        self.assertEqual(len(audit["blind_items"]),20)
        from training.aram_v2_author import score_blind
        labels = {k:dict(kind="defer",quote="어느 쪽") for k in audit["blind_items"]}
        scored = score_blind(audit,labels)
        self.assertEqual(scored["counts"],{"H":1,"V":1})
        self.assertTrue(all(p["same_kind"] for p in scored["pairs"]))
        with self.assertRaisesRegex(ChainError,"incomplete"):
            score_blind(audit,{})
        labels[next(iter(labels))]["quote"] = "지어낸 말"
        with self.assertRaisesRegex(ChainError,"invalid blind"):
            score_blind(audit,labels)
        for item in audit["blind_items"].values():
            self.assertEqual(set(item),{"context","output"})
            self.assertNotIn("H: ",item["context"])
        self.assertFalse(report["training_authorized"])
        with self.assertRaisesRegex(ChainError,"identity opening"):
            draft(dict(blank(),slot="I01"))

    def setUp(self):
        from test_chain_successor import adapter_for_logic
        self.adapter = adapter_for_logic()

    def test_pilot(self):
        from training.aram_v2_author import check_batch, curriculum
        plan = curriculum.allocation()
        self.assertEqual(plan["totals"]["trajectories"],250)
        self.assertEqual(plan["totals"]["matched_pairs"],dict(H=10,V=10))
        self.assertEqual(plan["train_interest"],20)
        self.assertEqual(len(orders("pilot")),200)
        for family,axis in (("T01","H"),("T12","V")):
            sources = pilot_control(family)
            batch = check_batch(sources,self.adapter)
            self.assertEqual(batch["matched_openings"][0]["axis"],axis)
            self.assertEqual(batch["shortcut_review"]["axes"][0][2],axis)
            self.assertEqual(len(batch["shortcut_review"]["blind_items"]),2)
            self.assertFalse(batch["training_authorized"])
            row = batch["reports"][2]
            self.assertNotIn("bridge",str(row["evidence"][0]["messages"]))
            self.assertEqual(len(row["review_required"]),12)
            row["evidence"][0]["messages"][1]["content"] += "다른 정보"
            with self.assertRaisesRegex(ChainError,"changed other"):
                curriculum.compare_pair(batch["reports"])
            sources[1]["seed"][axis.lower()] = 0
            with self.assertRaisesRegex(ChainError,"paired seed"):
                draft(sources[1])

    def test_reuse_requires_access(self):
        from training.aram_v2_curriculum import check_link
        s = pilot_control()[2]
        report = draft(s)
        data = report["evidence"]
        with self.assertRaisesRegex(ChainError,"timing"):
            check_link(report["order"],data,dict(s["link"],to=1))
        with self.assertRaisesRegex(ChainError,"unlocated"):
            check_link(report["order"],data,dict(s["link"],decision="@carry"))
        data[-1]["own_context"] = []
        data[-1]["messages"][1]["content"] += "다른 이유"
        with self.assertRaisesRegex(ChainError,"absent"):
            check_link(report["order"],data,s["link"])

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
        sources = [flow_source(slot,i) for i,slot in enumerate(orders().values())]
        result = check_batch(sources, self.adapter)
        self.assertEqual(result["supervised_calls"], 15)
        self.assertFalse(result["training_authorized"])
        with self.assertRaisesRegex(ChainError, "assigned history"):
            check_batch(sources[1:], self.adapter)
        last = flow_source(orders()["B5"],3)
        with self.assertRaisesRegex(ChainError, "duplicate supervision"):
            check_batch(sources[:-1]+[last], self.adapter)

    def test_companion_pack_and_producer_isolation(self):
        from training.aram_v2_author import check_batch, brief
        companion = orders("interest")
        self.assertEqual(len(companion),10)
        for slot in orders(None).values():
            packet = brief(slot)
            self.assertIn("intensity",packet["preference_review"])
            self.assertTrue(all(packet[f"L{i}"] for i in range(1,6)))
        sources = [flow_source(slot,i) for i,slot in enumerate(companion.values())]
        result = check_batch(sources,self.adapter)
        self.assertEqual(result["flows"],dict(solo=7,interlude=2,exchange=1))
        self.assertEqual(set(result["target_tokens"]),{"without_say","with_say"})
        for report in result["reports"]:
            for row in report["evidence"]:
                self.assertNotIn(report["preference_review"]["focus"],str(row["messages"]))
                self.assertNotIn(report["order"]["review_probe"],str(row["messages"]))
        sources[-1] = flow_source(orders()["B5"], 18)
        with self.assertRaisesRegex(ChainError, "assigned history"):
            check_batch(sources,self.adapter)

    def test_solo_rejects_fake_user_and_external_ask(self):
        for initial, answers, output in [
            ({"user":"계속"},None,"@carry\n음"),
            ({},{"이게 뭐야?":"대답"},"@ask\n이게 뭐야?\n\n@carry\n음"),
            ({},None,"@say\n저기\n\n@carry\n음"),
        ]:
            s = blank()
            s.update(slot="D1",answers=answers,turns=[initial])
            complete(s,None,output)
            for _ in range(2):
                s["turns"].append({})
                result=complete(s,None,"@carry\n계속")
            self.assertEqual(result["status"],"revise")
            self.assertFalse(result["flow"]["met"])
        s = blank()
        s["slot"]="D1"
        complete(s,None,"@carry\n처음","context_only")
        s["turns"].append({})
        self.assertEqual(complete(s,None,"@carry\n다음")["status"],"revise")

    def test_interlude_does_not_require_a_reply(self):
        s = blank()
        s["slot"]="A3"
        s["turns"][0]["user"]="그거 그냥 궁금해서 그런 거 아냐?"
        row=complete(s,None,"@carry\n궁금해서라…")["evidence"][0]
        s["turns"].append(dict(ack_users=row["pending"], speech=["self_talk"]))
        complete(s,None,"@say\n잠깐만…\n\n@carry\n그때는 이미 결말을 알았는데?")
        s["turns"].append({})
        result=complete(s,None,"@carry\n그 뒤에도 다시 읽었잖아")
        self.assertEqual(result["flow"]["self_directed_after_input"],2)
        self.assertEqual(result["status"], "needs_tokenizer")
        self.assertEqual(result["evidence"][-1]["outbox"][0]["status"], "queued")
        s["turns"].pop()
        self.assertEqual(draft(s)["status"],"revise")

    def test_audible_aside_keeps_solo_and_does_not_imply_dialogue(self):
        s=flow_source(orders()["A1"],0)
        r=draft(s,self.adapter)
        self.assertTrue(r["flow"]["met"])
        self.assertEqual(r["flow"]["user_events"],0)
        self.assertEqual(r["flow"]["speech_actions"],{"self_talk":1})
        self.assertEqual(r["flow"]["calls_without_say"],1)
        self.assertNotIn("self_talk",str(r["evidence"][1]["messages"]))
        s=blank()
        s.update(slot="A5",turns=[{"speech":["self_talk"]}])
        complete(s,None,"@say\n아 맞다\n\n@carry\n그거였네")
        s["turns"].append({"user":"뭐가?"})
        self.assertEqual(complete(s,None,"@carry\n어떻게 말하지?")["status"],"revise")
        s["turns"][0]["speech"]=["dialogue"]
        s["turns"][1]={"user":"뭐가?"}
        self.assertEqual(complete(s,None,"@carry\n어떻게 말하지?")["status"],"needs_tokenizer")
        s["turns"][1]["speech"]=["self_talk"]
        with self.assertRaisesRegex(ChainError,"one speech intent"):
            draft(s)
