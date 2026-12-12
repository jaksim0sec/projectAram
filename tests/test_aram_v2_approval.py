"""Cryptographic negative tests and temporary, non-training release diagnostics."""
import base64
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from training import aram_v2_approval as approval
from training import aram_v2_production as production
from training import aram_v2_exp1 as trainer
from aram_runtime import protocol_sft as durable
from test_aram_v2_production_pipeline import fixture,make_review

def command(*args):
    return subprocess.run(["openssl",*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

class TestKeys:
    """Ephemeral CI-only principals, not an owner approval or real reviewer."""
    def __init__(self,root,trust,extra_roles=None):
        self.root=root;self.trust=trust;trust.mkdir()
        self.roles={"fixture-author":"author","fixture-reviewer":"reviewer","test-owner":"owner","test-auditor":"auditor"}
        self.roles.update(extra_roles or {})
        policy={"schema":approval.DOMAIN,"principals":{}}
        for actor,role in self.roles.items():
            private=trust/(actor+".key"); public=trust/(actor+".pem")
            command("genpkey","-algorithm","ED25519","-out",str(private))
            command("pkey","-in",str(private),"-pubout","-out",str(public))
            policy["principals"][actor]=dict(role=role,public_key=public.name,key_sha256=durable.digest(public),active=True)
        self.path=trust/"policy.json"
        production.write(self.path,policy)
        self.policy_hash=durable.digest(self.path)
        self.authority=approval.Authority(root,self.path,self.policy_hash)

    def sign(self,path,stage,actor,binding):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"message"
            f.write_bytes(approval.message(stage,actor,binding))
            sig=command("pkeyutl","-sign","-inkey",str(self.trust/(actor+".key")),"-rawin","-in",str(f)).stdout
        production.write(path,dict(domain=approval.DOMAIN,stage=stage,actor=actor,binding=binding,
                                   signature=base64.b64encode(sig).decode("ascii")))

    def plan(self,plan):
        path=self.root/"plan.json"
        binding=dict(policy_sha256=self.policy_hash,plan_sha256=durable.digest(path),dataset_id=plan["dataset_id"],
                     version=plan["version"],purpose="reviewed-data-preparation-only",training_authorized=False)
        self.sign(self.root/"approvals"/"plan.json","plan","test-owner",binding)

    def source(self,s):
        binding=dict(policy_sha256=self.policy_hash,plan_sha256=durable.digest(self.root/"plan.json"),
                     source_sha256=durable.digest(s))
        self.sign(s.with_suffix(".signature.json"),"source","fixture-author",binding)

    def review(self,s,r,v):
        binding=dict(policy_sha256=self.policy_hash,plan_sha256=durable.digest(self.root/"plan.json"),
                     source_sha256=durable.digest(s),replay_sha256=durable.digest(r),review_sha256=durable.digest(v))
        self.sign(v.with_suffix(".signature.json"),"review","fixture-reviewer",binding)


@unittest.skipUnless(shutil.which("openssl"),"OpenSSL required")
class ApprovalTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"dataset";self.root.mkdir()
        self.keys=TestKeys(self.root,Path(tmp.name)/"trust")
        self.authority=self.keys.authority

    def test_signature_exact_bytes_roles_revocation_and_pin(self):
        path=self.root/"receipt.json"; binding={"sha256":"a"*64}
        self.keys.sign(path,"review","fixture-reviewer",binding)
        self.assertEqual(self.authority.verify(path,"review","reviewer",binding),"fixture-reviewer")
        for stage,role,b in (("source","reviewer",binding),("review","owner",binding),("review","reviewer",{"sha256":"b"*64})):
            with self.assertRaises(ValueError):self.authority.verify(path,stage,role,b)
        original=production.load(path);bad=copy.deepcopy(original)
        sig=bytearray(base64.b64decode(bad["signature"]));sig[0]^=1
        bad["signature"]=base64.b64encode(sig).decode()
        production.write(path,bad)
        with self.assertRaises(ValueError):self.authority.verify(path,"review","reviewer",binding)
        production.write(path,original)
        with self.assertRaises(ValueError):approval.Authority(self.root,self.keys.path,"0"*64)
        policy=production.load(self.keys.path)
        policy["principals"]["fixture-reviewer"]["active"]=False
        production.write(self.keys.path,policy)
        with self.assertRaises(ValueError):approval.Authority(self.root,self.keys.path,durable.digest(self.keys.path))

    def test_same_public_key_and_workspace_trust_rejected(self):
        policy=production.load(self.keys.path)
        reviewer=policy["principals"]["fixture-reviewer"]
        reviewer.update(public_key=policy["principals"]["fixture-author"]["public_key"],
                        key_sha256=policy["principals"]["fixture-author"]["key_sha256"])
        production.write(self.keys.path,policy)
        with self.assertRaisesRegex(ValueError,"same public key"):approval.Authority(self.root,self.keys.path,durable.digest(self.keys.path))
        p=self.root/"fake-trust.json";production.write(p,policy)
        with self.assertRaises(ValueError):approval.Authority(self.root,p,durable.digest(p))

    def test_unsigned_plan_and_fixture_release_refused(self):
        fixture(self.root)
        from test_aram_v2_exp1 import adapter
        with self.assertRaisesRegex(ValueError,"fixture cannot"):production.release_production(self.root,adapter(),authority=self.authority)
        plan=production.load(self.root/"plan.json");plan["dataset_id"]="test-production-unsigned"
        production.write(self.root/"plan.json",plan)
        with self.assertRaises(ValueError):production.check_plan(self.root)
        with self.assertRaises(ValueError):production.check_plan(self.root,self.authority)
        self.keys.plan(plan)
        # An authenticated plan still needs an actual assignment artifact.
        with self.assertRaisesRegex(ValueError,"signed author orders"):
            production.check_plan(self.root,self.authority)
        with self.assertRaises(ValueError):production.check_adapter(plan,adapter())


def actual_signed_fixture(snapshot):
    """Called by pinned-tokenizer CI; signed synthetic roles exercise the same release path.
    Temporary fixture only, no model, production corpus, genuine audit, or training permission.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"dataset";root.mkdir()
        keys=TestKeys(root,Path(tmp)/"trust")
        authority=keys.authority
        paths=fixture(root)
        plan=production.load(root/"plan.json")
        plan["dataset_id"]="test-production-mechanics"
        slots=[]
        for path in paths:
            src=production.load(path)
            word=src["operations"][0]["title"].split()[0]
            src["coverage_ids"].append("S02")
            slot={k:src[k] for k in production.pilot.MATCH}
            slot.update(coverage_ids=src["coverage_ids"],scenario="S02",chain="transfer",goal="use visible evidence",
                        alternate="defer uncertain interpretation",failure="assert unseen result",calls={})
            for op in src["operations"]:
                if op.get("purpose")=="supervised":
                    focus=op["target"].split("@conclude\n")[-1]
                    op["expected"]["next_focus"]=focus
                    slot["calls"][op["call_id"]]=dict(visible_before=word,focus_after=focus,effect=op["expected"]["effect_oracle"])
            slot["route"]=production.pilot.route(src)
            slot["setup"]={k:src[k] for k in production.pilot.SETUP}
            production.write(path,src)
            slots.append(slot)
        production.write(root/"allocation.json",dict(schema="aram-author-orders-v1",stage="batch",slots=slots))
        plan["allocation_review"]=production.artifact(root,root/"allocation.json")
        plan["tokenizer_sha256"]=production.tokenizer_identity()
        production.write(root/"plan.json",plan)
        keys.plan(plan)
        adapter=production.load_production_adapter(snapshot)
        triples=[]
        for s in paths:
            keys.source(s)
            r=production.replay(root,s,adapter,authority=authority)
            v=make_review(root,s,r)
            keys.review(s,r,v)
            triples.append((s,r,v))
        s,r,v=triples[0]
        old=production.load(v)
        bad=copy.deepcopy(old);bad["items"][0]["rationale"]="changed after signature"
        production.write(v,bad)
        try:production.review_rows(root,s,r,v,adapter,authority=authority)
        except ValueError:pass
        else:raise AssertionError("modified review admitted")
        production.write(v,old)
        candidate=production.stage_production(root,triples,adapter,authority=authority)
        manifest=production.load(candidate/"manifest.json")
        analysis=production.load(candidate/"pilot-analysis.json")
        assert len(analysis["by_split"])==3 and all(c["scenario"]=={"S02":1} and c["role_rows"]["cognition"]==4
                   for c in analysis["by_split"].values())
        assert manifest["review_status"]=="pending_release" and not manifest["experiment1_training_authorized"]
        try:trainer.inspect_export(candidate,manifest,adapter,4608)
        except ValueError:pass
        else:raise AssertionError("pending candidate admitted")
        # Synthetic signed test audit verifies mechanics only, not actual data quality.
        audit_path=root/"approvals"/"dataset-audit.json"
        evidence=root/"fixture-audit-only.json"
        production.write(evidence,{"scope":"mechanical fixture only, no semantic acceptance"})
        audit={"decision":"PASS","criteria":{c:{"status":"PASS","evidence":[production.artifact(root,evidence)]}
                  for c in production.AUDIT_CRITERIA}}
        production.write(audit_path,audit)
        binding=dict(policy_sha256=keys.policy_hash,plan_sha256=durable.digest(root/"plan.json"),
                     candidate_seal_sha256=durable.digest(candidate/durable.SEAL),
                     manifest_sha256=durable.digest(candidate/"manifest.json"),audit_sha256=durable.digest(audit_path),
                     training_authorized=False)
        ap=root/"approvals"/"dataset-audit.signature.json"
        keys.sign(ap,"dataset-audit","test-auditor",binding)
        owner_binding=dict(binding,auditor="test-auditor",audit_signature_sha256=durable.digest(ap))
        op=root/"approvals"/"dataset-release.signature.json"
        keys.sign(op,"dataset-release","test-owner",dict(owner_binding,manifest_sha256="0"*64))
        try:production.release_production(root,adapter,authority=authority)
        except ValueError:pass
        else:raise AssertionError("wrong release hash admitted")
        assert not (root/"released").exists()
        keys.sign(op,"dataset-release","test-owner",owner_binding)
        released=production.release_production(root,adapter,authority=authority)
        assert durable.sealed_files_valid(released)
        manifest=production.load(released/"manifest.json")
        assert manifest["review_status"]=="approved" and manifest["experiment1_training_authorized"] is False
        assert production.release_production(root,adapter,authority=authority)==released
        report=trainer.inspect_export(released,manifest,adapter,4608)
        assert sum(sum(x["rows"].values()) for x in report.values())==24
        print("SIGNED_RELEASE_FIXTURE_PASS 24 rows, training_authorized=false; ephemeral test keys only",flush=True)
        return report


if __name__=="__main__":unittest.main()
