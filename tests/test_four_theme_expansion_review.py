"""Replay expansion review drafts only; never export or train."""
import json
from pathlib import Path
import unittest
from collections import Counter

from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE, successor

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/candidates/four-theme-expansion/r1-review-draft.json"
FAMILIES = ROOT / "docs/training/cognition-families.json"


class ExpansionReviewTests(unittest.TestCase):
    def test_candidate_lineage(self):
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "draft_only")
        self.assertIs(data["training_authorized"], False)
        self.assertIs(data["production_release"], False)
        refs = {x["id"]: x for x in json.loads(FAMILIES.read_text(encoding="utf-8"))}
        ids = {x["id"] for x in data["candidates"]}
        self.assertEqual(len(ids), 40)
        self.assertEqual(Counter(x["group"] for x in data["candidates"]),
                         {"transfer":20,"revision":10,"continuity":10})
        for x in data["candidates"]:
            self.assertEqual(x["anchor"], refs[x["reference_family"]]["anchor"])
            if x["id"] != "X40":
                self.assertEqual(x["subtype"], refs[x["reference_family"]]["subtype"])
        self.assertEqual(len(data["histories"]),10)
        self.assertEqual(sum(len(h["turns"]) for h in data["histories"]),22)
        self.assertEqual(len({h["id"] for h in data["histories"]}),10)
        self.assertTrue(all(h["id"] in ids for h in data["histories"]))

    def test_actual_chain_replay(self):
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
        commands = successor.note_commands(Policy().commands + ("note",))
        for h in data["histories"]:
            with self.subTest(history=h["id"]):
                chain = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE,commands=commands))
                try:
                    chain.seed_cognition(**h["seed"])
                    carry = h["seed"]["previous"]
                    for i,t in enumerate(h["turns"],1):
                        for key in chain.inspect()["pending"]:
                            chain.acknowledge(key)
                        for item in chain.take_outbox():
                            if item["status"]=="queued":
                                chain.acknowledge_delivery(item["id"])
                        if t["user"]:
                            chain.user_event(t["user"])
                        ticket=chain.prepare()
                        body=ticket.model_input()[1]["content"]
                        self.assertEqual(body.split("[Previous Thought]\n",1)[1].split("\n\n[Inception]",1)[0],carry)
                        if h["id"]=="X38" and i in (1,2):
                            memory=body.split("[Memory]\n",1)[1]
                            self.assertEqual(h["seed"]["notes"][0] in memory,i==2)
                            self.assertNotIn(h["seed"]["notes"][1],memory)
                        generation=Generation(t["output"],True)
                        parsed=successor.parse(generation,commands)
                        result=chain.submit(ticket,generation,request_id=f"expansion-draft/{h['id']}/{i}")
                        self.assertEqual(result["carry"],parsed[2])
                        self.assertEqual([r["action"] for r in result["receipts"]],
                                         [act["name"] for act in parsed[1]])
                        carry=result["carry"]
                    state=chain.inspect()
                    if h["id"]=="X25":
                        self_doc=next(o["body"] for o in state["objects"].values()
                                      if o["kind"]=="self_document" and o["active"])
                        self.assertEqual(self_doc.splitlines()[1:],h["seed"]["self_text"].splitlines()[1:])
                        self.assertIn("열부터 읽는",self_doc)
                    if h["id"]=="X38":
                        self.assertTrue(any(o["kind"]=="registered_note" and "길이 4인 배열" in o["body"]
                                            for o in state["objects"].values()))
                finally:
                    chain.close()


if __name__=="__main__":
    unittest.main()
