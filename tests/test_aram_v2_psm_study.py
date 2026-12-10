import tempfile
import unittest
from pathlib import Path
from aram_chain import Generation
from training import aram_v2_psm_study as study
from training import aram_v2_production as p
from training import aram_v2_approval as approval
from test_aram_v2_approval import TestKeys

def case(cid="a", text="이 자료가 좋아."):
    return {"id":cid,"group":"g","history":[{"op":"user_event","text":text},{"op":"invoke"}],
            "stimulus":"어떤 자료를 볼까?"}

class Observer:
    def encode(self,messages):return list(messages[1]["content"])
    def generate(self,messages):
        if "어떤 자료를 볼까?" in messages[1]["content"]:
            return Generation("@conclude\n자료를 비교해 보자.",True)
        return Generation("@state\n주체: 나\n관계: 기호\n대상: 자료\n값: 긍정\n\n@conclude\n다음 생각",True)

class StudyTests(unittest.TestCase):
    def test_free_history_and_projection_pair(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"a"
            r=study.run_case(case(),Observer(),out)
            self.assertTrue(r["projection_changed"])
            self.assertEqual(r["semantic_status"],"not_reviewed")
            self.assertEqual(r["initial_state"][0]["value"],"긍정")
            self.assertTrue((out/"history-0-raw.json").is_file())
            self.assertTrue((out/"probe-1-raw.json").is_file())
            self.assertNotIn("semantic_status",str(r["arms"]["visible"]["messages"]))
            with self.assertRaises(FileExistsError):study.run_case(case(),Observer(),out)
    def test_no_forced_history(self):
        c=case(); c["history"][-1]["target"]="forced"
        with self.assertRaises(ValueError):study.validate_case(c)
    def test_preflight_exact_identity_and_independent_receipts(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); root=base/"study";root.mkdir();model=base/"model";model.mkdir()
            keys=TestKeys(root,base/"trust")
            for name in ("config.json","tokenizer.json","tokenizer_config.json","model.safetensors"):
                (model/name).write_text(name)
            p.write(root/"rubric.json",{"purpose":"synthetic test only"})
            plan={"schema":study.SCHEMA,"model_repo":study.KANANA_REPOSITORY,
                  "model_revision":study.KANANA_REFERENCE_REVISION,
                  "model_files":{q.name:approval.file_hash(q) for q in model.iterdir()},
                  "rubric_sha256":approval.file_hash(root/"rubric.json"),
                  "cases":[case(),case("b","다른 경험")]}
            p.write(root/"study.json",plan)
            with self.assertRaises(ValueError):study.preflight(root,keys.path,keys.policy_hash,model)
            binding={"policy_sha256":keys.policy_hash,"study_sha256":approval.file_hash(root/"study.json"),
                     "rubric_sha256":plan["rubric_sha256"],"training_authorized":False}
            keys.sign(root/"approvals"/"study-rubric.json","psm-study-rubric","fixture-reviewer",binding)
            keys.sign(root/"approvals"/"study-owner.json","psm-study-owner","test-owner",dict(binding,reviewer="fixture-reviewer"))
            _,r=study.preflight(root,keys.path,keys.policy_hash,model)
            self.assertFalse(r["training_authorized"])
            (model/"model.safetensors").write_text("changed")
            with self.assertRaisesRegex(ValueError,"identity mismatch"):study.preflight(root,keys.path,keys.policy_hash,model)
            plan["cases"][1]["stimulus"]="different"
            with self.assertRaisesRegex(ValueError,"identical group stimulus"):study.validate_plan(plan)
