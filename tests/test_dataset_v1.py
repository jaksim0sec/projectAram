import unittest
from copy import deepcopy
from aram_runtime.dataset_v1 import replay, replay_batch
from aram_runtime.store import ContractError


def plan():
    return {"version":1,"episode_id":"e1","group_id":"g1","world_id":"w1","seed":7,"mode":"protocol","turns":[
        {"session":"a","user":"파란 책을 골랐어.","expect_reply":True,"allow_memory":True,"allow_state_updates":False,
         "calls":["@remember\ntitle: 책\nquote: 파란 책을 골랐어.\nmeaning: 선택 기록\n@end","@say 기록했어."],
         "expected_speech":["기록했어."]},
        {"session":"b","user":"전에 어떤 책을 골랐지?","expect_reply":True,"allow_memory":False,"allow_state_updates":False,
         "calls":["@search 책","@recall m1","@say 파란 책을 골랐어."],"expected_speech":["파란 책을 골랐어."]}]}


class DatasetTests(unittest.TestCase):
    def test_actual_paired_replay(self):
        p=plan()
        a=replay(p)
        self.assertEqual(a,replay(p))
        self.assertEqual(len(a["rows"]),5)
        self.assertEqual(a["metadata"]["review_status"],"unreviewed")
        self.assertEqual(a["rows"][0]["canonical"]["route"],"update")
        self.assertIn("mutation",a["rows"][1]["flat"]["prompt"][1]["content"])
        self.assertEqual(a["rows"][3]["canonical"]["need"]["kind"],"experience.get")
        self.assertIn("파란 책",a["rows"][4]["flat"]["prompt"][1]["content"])

    def test_reject_fabrication_and_cross_group(self):
        p=plan();p["turns"][1]["calls"][1]="@recall m9"
        with self.assertRaises(ContractError):replay(p)
        a=plan();b=deepcopy(a);b["episode_id"]="e2";b["group_id"]="g2"
        with self.assertRaises(ContractError):replay_batch([a,b])

    def test_observer_and_state_from_runtime(self):
        p=plan();p["mode"]="cognition";p["turns"]=[{"session":"s","user":"결과를 확인했어.","expect_reply":True,
            "allow_memory":False,"allow_state_updates":False,"calls":["@say 확인했어."],"expected_speech":["확인했어."],
            "observation":{"proposal":"@observe known\nquote: 결과를 확인했어.\nentity: device\ntopic: check\nkind: task_result\ndetail: 결과 확인\n@end",
              "elapsed":1,"measurement":{"evidence":"independent synthetic fixture","progress":0.5}}}]
        a=replay(p)
        self.assertEqual(a["rows"][0]["kind"],"observer")
        self.assertEqual(a["rows"][1]["state_before_call"]["outcome"],0.5)
        self.assertNotIn("state_before_call",a["rows"][0])
        p["turns"][0]["allow_memory"]=True
        with self.assertRaises(ContractError):replay(p)


    def test_new_knowledge_acquisition_transfer_and_correction_fixture(self):
        import json
        from pathlib import Path
        path=Path(__file__).resolve().parents[1]/"docs/architecture/dataset-v1/knowledge-example.json"
        p=json.loads(path.read_text(encoding="utf-8"))
        result=replay(p)
        self.assertEqual(len(result["rows"]),11)
        self.assertEqual(result["metadata"]["review_status"],"unreviewed")
        reads=[r for r in result["rows"] if r.get("canonical",{}).get("route")=="read"]
        self.assertEqual(len(reads),4)
        self.assertEqual(reads[0]["canonical"]["need"]["tag"],"knowledge")
        self.assertEqual(len(reads[-1]["canonical"]["need"]["ids"]),2)
        self.assertIn("열린 창문",result["rows"][-1]["flat"]["prompt"][1]["content"])
        self.assertIn("작은 창문",result["rows"][-1]["flat"]["prompt"][1]["content"])

if __name__=="__main__":unittest.main()
