"""Contract-only CPU fixtures; no production corpus, model training or GPU."""
import json
import re
import tempfile
import time
import unittest
from pathlib import Path

from aram_chain import Chain, ChainError, Generation, Policy, _norm, appraisal, episode
from training import aram_v2_exp1 as trainer

ROOT=Path(__file__).resolve().parents[1]
CONTRACT=json.loads((ROOT/"docs/training/ARAM_V2_PRODUCTION_CONTRACT.json").read_text())
DOCS=("ARAM_V2_DATA_RULES.md","ARAM_V2_SCENARIO_METHOD.md","ARAM_V2_COMMAND_CASEBOOK.md")


class ContractTests(unittest.TestCase):
    def test_registry_and_allocation(self):
        ids={}
        for name in DOCS:
            for x in re.findall(r"^\|\s*([A-Z]{1,3}\d{2})(?=[\s|·])",
                                 (ROOT/"docs/training"/name).read_text(),re.M):
                ids.setdefault(re.sub(r"\d","",x),[]).append(x)
        ids["LG"]=[f"LG{i:02}" for i in range(1,49)]
        self.assertEqual(ids,CONTRACT["registry"])
        self.assertEqual(sum(len(ids[k]) for k in CONTRACT["command_groups"]),75)
        self.assertEqual(set(CONTRACT["command_groups"].values()),set(Policy().commands)|{"ask","conclude"})
        a=CONTRACT["allocation"]
        self.assertEqual(sum(a["primary_percent"].values()),100)
        self.assertEqual(sum(a["split_group_target_percent"].values()),100)
        self.assertEqual(a["eligible_appraisal_percent"],20)
        self.assertEqual(a["minimum_history_profiles"],5)
        self.assertEqual(CONTRACT["consumer"]["schema"],trainer.SCHEMA)
        self.assertEqual(tuple(CONTRACT["consumer"]["roles"]),trainer.ROLES)
        self.assertFalse(CONTRACT["consumer"]["training_authorized_default"])

    def test_source_replay_review_separation(self):
        schemas=CONTRACT["schemas"]
        source=schemas["source"]["properties"]
        invoke=next(x for x in source["operations"]["items"]["oneOf"] if x["properties"]["op"].get("const")=="invoke")
        self.assertNotIn("messages",invoke["properties"])
        self.assertNotIn("result",invoke["properties"])
        self.assertIn("expected",invoke["properties"])
        self.assertIn("messages",schemas["replay"]["properties"]["operations"]["items"]["properties"])
        self.assertIn("reviewer",schemas["review"]["required"])
        self.assertIn("safety_and_permissions",CONTRACT["critical_criteria"])
        self.assertIn("source_rights_privacy",CONTRACT["critical_criteria"])
        self.assertEqual(schemas["plan"]["properties"]["training_authorized"],{"const":False})

    def test_actual_ticket_to_consumer_and_invalid_diagnostic(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Chain(Path(tmp)/"fixture.sqlite")
            try:
                first="@conclude\n두 설명의 차이를 비교해 보자."
                t=c.prepare()
                c.submit(t,Generation(first,True))
                second=c.prepare()
                self.assertIn("두 설명의 차이를 비교해 보자.",second.model_input()[1]["content"])
                target="@conclude\n지금은 더 확인할 정보가 없다."
                r=c.submit(second,Generation(target,True))
                self.assertEqual(r["conclude"],"지금은 더 확인할 정보가 없다.")
                # Structural fixture only; hash derives from actual captured bytes, not an invented receipt.
                raw={"messages":second.model_input(),"target":target,"result":r}
                digest=appraisal.experience.digest(raw)
                row=dict(id="fixture-call",family="fixture-family",role="cognition",review="accepted",
                         replay_sha256=digest,messages=second.model_input(),target=target,commands=list(c.policy.commands))
                self.assertEqual(trainer.check_row(row),row)
                before=c.inspect()
                bad=c.prepare()
                with self.assertRaises(ChainError):
                    c.submit(bad,Generation("@read\nr999\n\n@conclude\n확인",True))
                self.assertEqual(c.inspect(),before)
                # A diagnostic is not an exportable target even if it parses: reject status stays unreviewed.
                with self.assertRaises(ValueError):
                    trainer.check_row(dict(row,review="rejected"))
            finally:
                c.close()

    def test_actual_causal_candidate_and_exact_scoring_rows(self):
        # No calibration, no actual q admission; local source and committed interpretation only.
        c=Chain(":memory:",policy=Policy(experience_mode="combined",episode_recall=True,
                 context_mode="conditioned",assessment_mode="reviewed"))
        self.addCleanup(c.close)
        material=c.material("비교 자료","같은 길이의 두 문장은 설명 순서가 다르다.")
        def submit(target):
            t=c.prepare()
            return c.submit(t,Generation(target,True))
        submit("@conclude\n설명 순서가 다를 수 있으니 비교 자료를 확인하자.")
        ref=c.inspect()["aliases"][material]
        result=submit(f"@read\n{ref}\n\n@conclude\n받은 비교 자료의 설명 순서를 확인하자.")
        self.assertEqual(result["receipts"][0]["status"],"ok")
        submit("실제로 설명 순서가 다르다고 적혀 있다.\n@conclude\n길이와 설명 순서는 별개로 비교하자.")
        s=c.inspect()
        candidate=appraisal.candidate(s,_norm)
        ep=episode.derive(s,*s["history"][-2:])
        self.assertIsNotNone(candidate)
        self.assertIsNotNone(ep)
        self.assertFalse(any(o["kind"]=="context_assessment" for o in s["objects"].values()))
        symbols=tuple("ABCD")
        def row(role,messages,label,pair):
            choices=json.loads(messages[1]["content"])["choices"]
            return dict(id=pair+"-"+next(k for k,v in choices.items() if v==label),
                 family="fixture-family",role=role,review="accepted",replay_sha256=appraisal.experience.digest(messages),
                 messages=messages,target=next(k for k,v in choices.items() if v==label),
                 gold_label=label,symbols=list(symbols),pair_id=pair)
        aa=[row("appraisal",appraisal.messages_for(candidate["bundle"],symbols,reverse)[0],
                appraisal.KOREAN[0],"a") for reverse in (False,True)]
        self.assertNotEqual(aa[0]["target"],aa[1]["target"])
        class Recorder:
            def __init__(self):self.messages=[]
            def label_plan(self,messages,labels,**kwargs):return {}
            def score_labels(self,messages,labels,**kwargs):
                self.messages.append(messages)
                return {"log_probs":{k:0.0 for k in labels}}
        adapter=Recorder()
        # Real scoring prompt builder; equal scores deliberately abstain, no claim of model relevance.
        current=c.prepare().model_input()[1]["content"]
        self.assertIsNone(episode.relevance(adapter,current,episode.render(s,ep),time.monotonic()+5))
        self.assertEqual(len(adapter.messages),2)
        rr=[row("relevance",m,episode.LABELS[0],"r") for m in adapter.messages]
        self.assertNotEqual(rr[0]["target"],rr[1]["target"])
        for item in aa+rr:
            self.assertEqual(trainer.check_row(item),item)


if __name__=="__main__":
    unittest.main()
