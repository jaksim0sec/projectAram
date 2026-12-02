import json
import unittest
from copy import deepcopy
from aram_runtime.dataset_v1 import replay, fingerprint
from aram_runtime.store import ContractError
from aram_runtime.trajectory_data import (build_candidate, world_receipts, replay_authorized,
    generate_calibration, summarize, calibration_teacher, FINAL_ANSWER)

class TrajectoryDataTests(unittest.TestCase):
    def test_authority_rejects_self_report_and_tamper(self):
        p, r = build_candidate("abrupt", 11)
        bad = deepcopy(r)
        bad[0]["measurement"]["progress"] = -.33
        body = {k:v for k,v in bad[0].items() if k != "digest"}
        bad[0]["digest"] = fingerprint(body)
        for receipts in (bad, r[1:], list(reversed(r))):
            with self.assertRaises(ContractError):
                replay_authorized(p, receipts, regime="abrupt", seed=11)
        for change in ("measurement", "source", "target"):
            badp = deepcopy(p)
            if change == "measurement":
                badp["turns"][0]["observation"]["measurement"]["progress"] = -.33
            elif change == "source":
                badp["turns"][0]["user"] += " 변경"
            else:
                badp["turns"][0]["observation"]["proposal"] = badp["turns"][0]["observation"]["proposal"].replace("entity: inspection","entity: other")
            with self.assertRaises(ContractError):
                replay_authorized(badp, r, regime="abrupt", seed=11)
        with self.assertRaises(ContractError):
            replay_authorized(p, r, regime="abrupt", seed=29)
        def author(source):
            return calibration_teacher(source) | {"measurement": {"progress": 1}}
        with self.assertRaises(ContractError):
            build_candidate("abrupt", 11, author)

    def test_reproducibility_and_actual_snapshot_links(self):
        p, receipts = build_candidate("abrupt", 11)
        self.assertEqual(receipts, world_receipts("abrupt", 11))
        a = replay_authorized(p, receipts, regime="abrupt", seed=11)
        b = replay_authorized(p, receipts, regime="abrupt", seed=11)
        self.assertEqual(a, b)
        self.assertFalse(a["training_eligible"])
        self.assertEqual(len(a["links"]), 9)
        self.assertEqual(len(a["replay"]["rows"]), 18)
        for link, step in zip(a["links"], a["replay"]["trajectory"]["steps"]):
            self.assertEqual(link["event_id"], step["eventId"])
            self.assertEqual(link["state_before_call"], step["after"])

    def test_prefix_causality_and_prompt_boundary(self):
        p, r = build_candidate("recovery", 29)
        a = replay_authorized(p, r, regime="recovery", seed=29)
        short = deepcopy(p)
        short["turns"] = short["turns"][:3]
        prefix = replay(short, include_trajectory=True)
        self.assertEqual(prefix["rows"], a["replay"]["rows"][:len(prefix["rows"])])
        self.assertEqual(prefix["trajectory"]["steps"], a["replay"]["trajectory"]["steps"][:3])
        for row in a["replay"]["rows"]:
            if row["kind"] != "dialogue":
                continue
            prompt = json.loads(row["flat"]["prompt"][1]["content"])
            state = prompt["runtime"]["cognition"]
            self.assertEqual(set(state), {"version", "purpose", "stateHint", "recalled"})
            self.assertEqual(set(state["stateHint"]), {"fastDirection","slowDirection","driveDeviation"})
            text = row["flat"]["prompt"][1]["content"]
            self.assertNotIn("measurementEvidence", text)
            self.assertNotIn("receipt_manifest_digest", text)
            self.assertNotIn("inspection-world-v1:", text)
            self.assertNotIn("state_before_call", text)
            if row["turn_index"] < 8:
                self.assertNotIn("7개가 통과했다면", text)

    def test_reversals_unmeasured_and_factual_invariance(self):
        items = generate_calibration()
        self.assertEqual(len(items), 8)
        self.assertEqual(summarize(items)["dialogue_rows"], 72)
        self.assertEqual(summarize(items)["observer_rows"], 72)
        for x in items:
            regime = x["receipts"][0]["regime"]
            steps = x["replay"]["trajectory"]["steps"]
            e = [s["after"]["e"][0] for s in steps]
            if regime == "abrupt":
                self.assertGreater(e[3], 0)
                self.assertLess(e[7], 0)
            elif regime == "recovery":
                self.assertLess(e[3], 0)
                self.assertGreater(e[7], 0)
            elif regime == "unmeasured":
                self.assertTrue(all(s["after"]["outcome"] is None for s in steps))
                self.assertTrue(all(v == 0 for v in e))
            self.assertEqual(x["plan"]["turns"][-1]["expected_speech"], [FINAL_ANSWER])
            self.assertEqual(x["replay"]["rows"][-1]["canonical"]["speech"], [FINAL_ANSWER])

if __name__ == "__main__":
    unittest.main()
