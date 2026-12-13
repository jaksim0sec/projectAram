"""Review-only structural replay of title-linked original-25 expansion drafts."""
import hashlib
import json
from pathlib import Path
import unittest

from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE, successor

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "data/candidates/four-theme-expansion"
SOURCE = DIRECTORY / "original-25-r1-review-draft.json"
X_POOL = DIRECTORY / "r1-review-draft.json"


class Original25ExpansionTests(unittest.TestCase):
    def test_preserve_existing_pool_and_scope(self):
        j = json.loads(SOURCE.read_text(encoding="utf-8"))
        x_raw = X_POOL.read_bytes()
        x = json.loads(x_raw)
        blob = hashlib.sha1(f"blob {len(x_raw)}\0".encode() + x_raw).hexdigest()
        self.assertEqual(blob, j["coexistence"]["existing_x_blob"])
        self.assertEqual(len(x["candidates"]),40)
        self.assertEqual(len(x["histories"]),10)
        self.assertEqual(j["status"],"draft_only")
        self.assertFalse(j["training_authorized"])
        self.assertFalse(j["production_release"])
        self.assertFalse(j["source"]["full_original_verified"])
        expected = {f"O{i:02}" for i in range(1,26) if i not in (6,17,24,25)}
        self.assertEqual({c["id"] for c in j["candidates"]},expected)
        self.assertEqual(len(j["candidates"]),21)
        x_ids = {c["id"] for c in x["candidates"]}
        for c in j["candidates"]:
            self.assertTrue(set(c["related_existing"]).issubset(x_ids))
        priority = {c["id"] for c in j["candidates"] if c["priority"]=="priority"}
        self.assertEqual(priority,{h["id"] for h in j["histories"]})
        self.assertEqual(len(priority),9)
        self.assertEqual(sum(len(h["turns"]) for h in j["histories"]),22)

    def test_actual_chain_replay(self):
        j = json.loads(SOURCE.read_text(encoding="utf-8"))
        commands = successor.note_commands(Policy().commands + ("note",))
        for h in j["histories"]:
            with self.subTest(history=h["id"]):
                chain = Chain(":memory:",policy=Policy(profile=COGNITION_PROFILE,commands=commands))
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
                        ticket = chain.prepare()
                        body = ticket.model_input()[1]["content"]
                        self.assertEqual(body.split("[Previous Thought]\n",1)[1].split("\n\n[Inception]",1)[0],carry)
                        gen = Generation(t["output"],True)
                        parsed = successor.parse(gen,commands)
                        result = chain.submit(ticket,gen,request_id=f"original25-draft/{h['id']}/{i}")
                        self.assertEqual(result["carry"],parsed[2])
                        self.assertEqual([r["action"] for r in result["receipts"]],
                                         [a["name"] for a in parsed[1]])
                        carry = result["carry"]
                    state = chain.inspect()
                    self.assertEqual(next(o["body"] for o in state["objects"].values()
                                          if o["kind"]=="self_document" and o["active"]),
                                     h["seed"]["self_text"])
                finally:
                    chain.close()


if __name__ == "__main__":
    unittest.main()
