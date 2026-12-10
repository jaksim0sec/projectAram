"""Non-training, local CPU integration and actual SIGKILL recovery fixtures."""
import copy
import json
import multiprocessing
import os
import signal
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aram_chain import Policy, appraisal, episode
from training import aram_v2_production as p
from training import aram_v2_exp1 as trainer
from aram_runtime import protocol_sft as durable
from test_aram_v2_exp1 import adapter


def fixture(root):
    plan=dict(schema=p.VERSION,dataset_id="fixture-only",version="v1",runtime_files=trainer.fingerprint(),
              model_repo=trainer.BASE,model_revision=trainer.REVISION,tokenizer_sha256="0"*64,
              author_ids=["fixture-author"],reviewer_ids=["fixture-reviewer"],split_manifest=[],fixtures=[],
              allocation_review=None,training_authorized=False)
    p.write(root/"allocation.json",{"scope":"non-training test only"})
    plan["allocation_review"]=p.artifact(root,root/"allocation.json")
    paths=[]
    for split,word in zip(("train","validation","sealed"),("색","길이","순서")):
        family="family-"+split
        plan["split_manifest"].append(dict(family=family,split=split))
        event=dict(op="material",title=word+" 자료",body=word+" 비교에는 기준이 필요하다.")
        f=root/"fixtures"/(split+".json")
        p.write(f,{"events":[event]})
        plan["fixtures"].append(dict(id=split,artifact=p.artifact(root,f),source="synthetic fixture",
                                     rights="test fixture",privacy_status="cleared"))
        def invoke(i,text,purpose="supervised",receipts=()):
            return dict(op="invoke",call_id=f"c{i}",purpose=purpose,resume=False,new=False,complete=True,target=text,
                        expected=dict(status="reject" if purpose=="diagnostic" else "commit",
                                      receipt_expectations=list(receipts),next_focus="fixture oracle",effect_oracle="fixture oracle"))
        s=dict(schema=p.VERSION,trajectory_id=split,revision=1,previous_revision=None,collection=family,family=family,
               parent=None,author="fixture-author",fixture_refs=[split],situation=word+" 비교",history_profile="fixture",
               activity_mode="M02",length_bin="medium",coverage_ids=["G04","RD01","AP01"],logical_primary="relational",
               dictionary_refs=[],policy=dict(commands=["read"],experience_profile="episode-hv-v1",
                                                assessment_mode="reviewed",clock_mode="calls",max_calls=4),
               local_answers=[],operations=[dict(event,key="mat",fixture_id=split),
                    invoke(0,"@conclude\n"+word+" 비교 기준을 알아보자.","context_only"),
                    invoke(1,"@read\nr1\n\n@conclude\n"+word+" 자료를 읽고 기준을 생각하자.",
                           receipts=[dict(action="read",status="ok")]),
                    invoke(2,word+" 비교 기준이 필요하다고 적혀 있다.\n@conclude\n"+word+" 기준을 구분하자."),
                    dict(op="reopen"),
                    invoke(3,"@conclude\n"+word+" 비교에서 다른 사례도 생각하자."),
                    invoke(4,"@conclude\n"+word+" 비교는 여기까지."),
                    invoke(5,"@read\nr999\n\n@conclude\n확인","diagnostic")])
        path=root/"source"/(split+".json")
        p.write(path,s);paths.append(path)
    p.write(root/"plan.json",plan)
    return paths


def make_review(root,source,replay):
    s=p.load(source);r=p.load(replay)
    items=[]
    def item(i,kind,evidence,label=None):
        return dict(item_id=i,kind=kind,verdict="accepted",gold_label=label,rationale="fixture-only assertion",
                    criteria=[dict(id=c,status="PASS",reason="synthetic fixture criterion",
                                   evidence_locators=evidence) for c in p.CONTRACT["required_criteria"]])
    for op,rec in zip(s["operations"],r["operations"]):
        if op.get("purpose")=="supervised":
            items.append(item(op["call_id"],"call",rec["evidence_locators"]))
    for q in r["scoring_opportunities"]:
        if q["status"]=="eligible":
            label=appraisal.KOREAN[0] if q["role"]=="appraisal" else episode.LABELS[0]
            items.append(item(q["id"],q["role"]+"_pair",q["source_locators"],label))
    path=root/"review"/(s["trajectory_id"]+".json")
    p.write(path,dict(schema=p.VERSION,source=p.artifact(root,source),replay=p.artifact(root,replay),
                      author=s["author"],reviewer="fixture-reviewer",adjudicator=None,items=items,decision="accepted"))
    return path


def kill_replay(root,source):
    original=p.publish
    def interrupted(stage,dest):
        if dest.name=="op-0002":
            os.kill(os.getpid(),signal.SIGKILL)
        return original(stage,dest)
    with patch.object(p,"publish",interrupted):
        p.replay(root,source,adapter())


def kill_export(root,triples):
    original=p.publish
    def interrupted(stage,dest):
        if dest.name=="export":
            os.kill(os.getpid(),signal.SIGKILL)
        return original(stage,dest)
    with patch.object(p,"publish",interrupted):
        p.export_fixture(root,triples,adapter())


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.paths=fixture(self.root)

    def triples(self):
        out=[]
        for s in self.paths:
            r=p.replay(self.root,s,adapter())
            out.append((s,r,make_review(self.root,s,r)))
        return out

    def test_end_to_end_and_export_fail_closed(self):
        triples=self.triples()
        for s,r,v in triples:
            split,rows,lineage=p.review_rows(self.root,s,r,v,adapter())
            self.assertEqual(set(x["role"] for x in rows),set(trainer.ROLES))
            self.assertTrue(all("r999" not in x["target"] for x in rows))
            self.assertEqual(sum(x["role"]=="cognition" for x in rows),4)
            self.assertEqual(len(rows),len(lineage))
        result=p.export_fixture(self.root,triples,adapter())
        self.assertTrue(durable.sealed_files_valid(result))
        manifest=p.load(result/"manifest.json")
        self.assertFalse(manifest["experiment1_training_authorized"])
        self.assertEqual(manifest["review_status"],"fixture_only")
        with self.assertRaises(ValueError):
            trainer.inspect_export(result,manifest,adapter(),4608)
        self.assertEqual(set(p.load(result/"preflight.json")),{"train","validation","sealed"})
        count=sum(q["rows"] for shards in manifest["splits"].values() for q in shards)
        self.assertEqual(len((result/"lineage.jsonl").read_text().splitlines()),count)
        self.assertEqual(p.export_fixture(self.root,list(reversed(triples)),adapter()),result)
        print("V2_PRODUCTION_ROWS "+json.dumps(p.load(result/"preflight.json"),sort_keys=True),flush=True)

    def test_review_rejects_bad_criteria_or_author(self):
        s,r,v=self.triples()[0]
        old=p.load(v)
        for variant in ("author","criterion","locators","missing"):
            new=copy.deepcopy(old)
            if variant=="author":new["reviewer"]=new["author"]
            if variant=="criterion":new["items"][0]["criteria"][0]["status"]="NA"
            if variant=="locators":new["items"][0]["criteria"][0]["evidence_locators"]=["invented"]
            if variant=="missing":new["items"].pop()
            p.write(v,new)
            with self.assertRaises(ValueError):p.review_rows(self.root,s,r,v,adapter())

    def test_source_schema_fixture_integrity_and_replay_identity(self):
        s=self.paths[0]
        old=p.load(s)
        new=copy.deepcopy(old);new["operations"][1]["messages"]=[]
        p.write(s,new)
        with self.assertRaises(ValueError):p.replay(self.root,s,adapter())
        new=copy.deepcopy(old);new["operations"][0]["body"]="forged"
        p.write(s,new)
        with self.assertRaises(ValueError):p.replay(self.root,s,adapter())
        p.write(s,old);r=p.replay(self.root,s,adapter())
        new=copy.deepcopy(old);new["situation"]="edited"
        p.write(s,new)
        with self.assertRaises(ValueError):p.replay(self.root,s,adapter())
        p.write(s,old)
        record=p.load(r);record["operations"][1]["target"]="forged"
        p.write(r,record)
        v=make_review(self.root,s,r)
        with self.assertRaises(ValueError):p.review_rows(self.root,s,r,v,adapter())

    def test_actual_kill_and_resume_replay_and_export(self):
        ctx=multiprocessing.get_context("fork")
        child=ctx.Process(target=kill_replay,args=(self.root,self.paths[0]))
        child.start();child.join(30)
        if child.is_alive():child.kill();child.join();self.fail("replay child timeout")
        self.assertEqual(child.exitcode,-9)
        base=self.root/"journal"/"train-r1"
        prior=base/"op-0001"/"record.json"
        self.assertTrue(prior.is_file())
        before=durable.digest(prior)
        triples=self.triples()
        self.assertEqual(durable.digest(prior),before)
        self.assertTrue(any((self.root/"quarantine").iterdir()))
        c=ctx.Process(target=kill_export,args=(self.root,triples))
        c.start();c.join(30)
        if c.is_alive():c.kill();c.join();self.fail("export child timeout")
        self.assertEqual(c.exitcode,-9)
        self.assertFalse((self.root/"export").exists())
        result=p.export_fixture(self.root,triples,adapter())
        before=durable.digest(result/"manifest.json")
        self.assertEqual(p.export_fixture(self.root,triples,adapter()),result)
        self.assertEqual(durable.digest(result/"manifest.json"),before)
        self.assertTrue(durable.sealed_files_valid(result))
        print("V2_PRODUCTION_SIGKILL replay=-9 export=-9 preserved_operation_sha="+durable.digest(prior)
              +" final_manifest_sha="+before,flush=True)

    def test_linked_parent_and_forged_snapshot_rejected(self):
        source=self.paths[0];replay=p.replay(self.root,source,adapter())
        parent=p.load(replay)
        s=p.load(source)
        s["trajectory_id"]="branch"
        s["length_bin"]="linked"
        s["parent"]={"trajectory_id":"train","source":p.artifact(self.root,source),
                     "replay":p.artifact(self.root,replay),"snapshot":parent["final_snapshot"]}
        s["fixture_refs"]=[]
        op=copy.deepcopy(s["operations"][6])
        op["call_id"]="linked";op["target"]="@conclude\n이전 비교를 이어서 생각했다."
        s["operations"]=[op]
        path=self.root/"source"/"branch.json"
        p.write(path,s)
        branch=p.replay(self.root,path,adapter())
        record=p.load(branch)["operations"][0]
        self.assertIn("색 비교는 여기까지.",record["messages"][1]["content"])
        self.assertEqual(record["status"],"commit")
        # Even a consistent forged replay/snapshot reference cannot substitute for the parent journal.
        parent["final_snapshot"]=p.artifact(self.root,self.root/"journal"/"train-r1"/"op-0001"/"chain.sqlite")
        p.write(replay,parent)
        s["parent"]["replay"]=p.artifact(self.root,replay)
        s["parent"]["snapshot"]=parent["final_snapshot"]
        p.write(path,s)
        with self.assertRaises(ValueError):p.replay(self.root,path,adapter())

    def test_oracle_mismatch_preserves_failure(self):
        source=self.paths[0];s=p.load(source)
        s["operations"][2]["expected"]["receipt_expectations"][0]["status"]="no_match"
        p.write(source,s)
        with self.assertRaisesRegex(ValueError,"receipt oracle mismatch"):
            p.replay(self.root,source,adapter())
        stage=list((self.root/"journal"/"train-r1").glob(".pending-*"))
        self.assertEqual(len(stage),1)
        self.assertIn("receipt oracle mismatch",p.load(stage[0]/"failure.json")["error"])
        self.assertFalse((self.root/"replay"/"train-r1.json").exists())

    def test_corrupt_committed_operation_stops(self):
        s=self.paths[0];p.replay(self.root,s,adapter())
        path=self.root/"journal"/"train-r1"/"op-0002"/"record.json"
        path.write_text("{}")
        with self.assertRaises(ValueError):p.replay(self.root,s,adapter())
        self.assertEqual(path.read_text(),"{}")


if __name__=="__main__":
    unittest.main()


class AuthorOrdersTests(unittest.TestCase):
    def test_ownership_pair_and_invalid_assignments(self):
        from training import aram_v2_pilot as pilot
        bundles=[p.load(f) for f in sorted((p.ROOT/"docs/training/pilot-preview").glob("score-owner-*.json"))]
        self.assertEqual(len(bundles),2)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fixture(root)
            plan=p.load(root/"plan.json")
            plan["fixtures"]=[]
            plan["split_manifest"]=[dict(family="score-owner",split="train")]
            for b in bundles:
                tid=b["source"]["trajectory_id"]
                f=root/"fixtures"/(tid+".json")
                p.write(f,b["world"])
                plan["fixtures"].append(dict(id=tid,source="authored preview",rights="synthetic",privacy_status="cleared",
                                             artifact=p.artifact(root,f)))
            p.write(root/"plan.json",plan)
            allocation=dict(schema="aram-author-orders-v1",stage="batch",slots=[b["slot"] for b in bundles])
            orders=pilot.assignments(allocation,{"score-owner":"train"},p.CONTRACT["registry"])
            with self.assertRaisesRegex(ValueError,"allocation mismatch"):
                pilot.assignments(dict(allocation,stage="first-pilot"),{"score-owner":"train"},p.CONTRACT["registry"])
            records=[]
            for b in bundles:
                s=b["source"];slot=b["slot"]
                pilot.check_source(s,orders)
                path=root/"source"/(s["trajectory_id"]+".json")
                p.write(path,s)
                r=p.load(p.replay(root,path,adapter()))
                bins=p.CONTRACT["allocation"]["length_bins"]
                pilot.check_replay(s,r,slot,bins)
                calls=[rec for rec in r["operations"] if rec["op"]=="invoke"]
                records.append(calls)
                self.assertNotIn(slot["calls"]["interpret"]["visible_before"],calls[0]["messages"][1]["content"])
                for changed in (dict(s,coverage_ids=s["coverage_ids"]*2),dict(s,trajectory_id="unassigned"),
                                dict(s,logical_primary="scope")):
                    with self.assertRaises(ValueError):pilot.check_source(changed,orders)
                with self.assertRaisesRegex(ValueError,"length"):
                    pilot.check_replay(dict(s,length_bin="long"),r,slot,bins)
                bad=copy.deepcopy(slot)
                bad["calls"]["interpret"]["visible_before"]="미래에 받게 될 새 답"
                with self.assertRaisesRegex(ValueError,"before call"):pilot.check_replay(s,r,bad,bins)
                bad=copy.deepcopy(s);bad["operations"][-1]["expected"]["next_focus"]="unrelated"
                with self.assertRaisesRegex(ValueError,"oracle"):pilot.check_source(bad,orders)
                extra=dict(s,operations=[dict(op="reopen")]+s["operations"])
                with self.assertRaisesRegex(ValueError,"event order"):pilot.check_source(extra,orders)
            self.assertEqual(records[0][0]["messages"],records[1][0]["messages"])
            self.assertNotEqual(records[0][1]["messages"],records[1][1]["messages"])
