"""PSM fixture-only profile through existing production replay/review/export."""
import copy
import tempfile
import unittest
from pathlib import Path
from aram_chain import personal_state
from training import aram_v2_production as p
from training import aram_v2_exp1 as trainer
from aram_runtime import protocol_sft as durable
from test_aram_v2_exp1 import adapter
from test_aram_v2_production_pipeline import fixture, make_review


def psm_fixture(root):
    paths=fixture(root)
    plan=p.load(root/"plan.json")
    plan["version"]=p.PSM_FIXTURE_PROFILE
    p.write(root/"plan.json",plan)
    for path,concept in zip(paths,("수채화","도자기","종이접기")):
        src=p.load(path)
        src["schema"]=p.PSM_SOURCE_VERSION
        src["policy"]["commands"].append("state")
        def invoke(i,text,receipts=(),purpose="supervised"):
            return dict(op="invoke",call_id=f"psm{i}",purpose=purpose,resume=False,new=False,complete=True,
                        target=text,expected=dict(status="reject" if purpose=="diagnostic" else "commit",
                        receipt_expectations=list(receipts),next_focus="fixture oracle",effect_oracle="fixture oracle"))
        def update(i,value,status="ok"):
            return invoke(i,f"@state\n주체: 나\n관계: 기호\n대상: {concept}\n값: {value}\n\n@conclude\n{concept}에 대한 생각을 이어가자.",
                          [dict(action="state",status=status)])
        src["operations"] += [
            update(0,"긍정"),
            dict(op="reopen"),
            invoke(1,f"@conclude\n{concept}와 다른 주제도 생각해보자."),
            update(2,"긍정","unchanged"),
            update(3,"부정"),
            invoke(4,f"@conclude\n{concept}에 대한 생각이 달라졌다."),
            update(5,"미형성"),
            invoke(6,f"@state\n주체: 나\n관계: 기호\n대상: {concept}\n값: 있음\n\n@conclude\n확인",purpose="diagnostic"),
            invoke(7,f"@conclude\n{concept}에 대한 판단을 보류하자.")]
        p.write(path,src)
    return paths


def exercise(root, a):
    paths=psm_fixture(root)
    triples=[]
    row_count=0
    for path in paths:
        source=p.load(path)
        rp=p.replay(root,path,a)
        replay=p.load(rp)
        by_call={op["call_id"]:rec for op,rec in zip(source["operations"],replay["operations"])
                 if op["op"]=="invoke"}
        first=by_call["psm0"]
        assert personal_state.HEADER not in first["messages"][1]["content"]
        assert personal_state.HEADER in first["next_messages"][1]["content"]
        assert "좋아한다." in first["next_messages"][1]["content"]
        assert "좋아한다." in by_call["psm1"]["messages"][1]["content"]
        assert "좋아한다." in by_call["psm3"]["messages"][1]["content"]
        assert "좋아하지 않는다." in by_call["psm4"]["messages"][1]["content"]
        assert "아직 기호가 형성되지 않았다." in by_call["psm7"]["messages"][1]["content"]
        assert by_call["psm6"]["status"]=="reject" and by_call["psm6"]["no_effect"]
        after=p.load(p.resolve(root,by_call["psm2"]["after"]))
        before=p.load(p.resolve(root,by_call["psm2"]["before"]))
        assert personal_state.heads(after)==personal_state.heads(before)
        assert p.replay(root,path,a)==rp
        review=make_review(root,path,rp)
        split,rows,lineage=p.review_rows(root,path,rp,review,a)
        assert len(rows)==len(lineage)
        for row in rows:
            data=trainer.encode(a,row,4608)
            prefix=a.encode(row["messages"])
            assert data["labels"][:len(prefix)]==[-100]*len(prefix)
        row_count+=len(rows)
        triples.append((path,rp,review))
    out=p.export_fixture(root,triples,a)
    manifest=p.load(out/"manifest.json")
    assert durable.sealed_files_valid(out)
    assert manifest["fixture_only"] and not manifest["experiment1_training_authorized"]
    assert manifest["review_status"]=="fixture_only"
    try: trainer.inspect_export(out,manifest,a,4608)
    except ValueError: pass
    else: raise AssertionError("fixture admitted to trainer")
    return {"status":"PASS","rows":row_count,"preflight":p.load(out/"preflight.json"),
            "profile":p.PSM_FIXTURE_PROFILE,"training_authorized":False,
            "scope":"synthetic fixture replay and tokenizer transport, no model inference"}


class PSMProductionTests(unittest.TestCase):
    def test_sequential_runtime_review_export_and_mask(self):
        with tempfile.TemporaryDirectory() as temp:
            result=exercise(Path(temp),adapter())
            self.assertGreater(result["rows"],24)

    def test_v1_schema_unchanged_and_profile_cannot_enter_production(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            paths=psm_fixture(root)
            source=p.load(paths[0])
            plan=p.load(root/"plan.json")
            frozen=copy.deepcopy(p.CONTRACT["schemas"]["source"])
            p.validate(source,p.source_schema(plan))
            self.assertEqual(p.CONTRACT["schemas"]["source"],frozen)
            legacy=dict(plan,version="v1")
            with self.assertRaises(ValueError):
                p.validate(source,p.source_schema(legacy))
            legacy_source=dict(source,schema=p.VERSION)
            with self.assertRaises(ValueError):
                p.validate(legacy_source,p.source_schema(legacy))
            p.write(root/"plan.json",dict(plan,dataset_id="real-production"))
            with self.assertRaisesRegex(ValueError,"fixture-only"):
                p.check_plan(root)
            p.write(root/"plan.json",plan)
            with self.assertRaises(ValueError):
                p.release_production(root,adapter(),authority=None)

    def test_forged_state_input_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            path=psm_fixture(root)[0]
            source=p.load(path)
            source["operations"][-1]["messages"]=[{"role":"user","content":"forged state"}]
            p.write(path,source)
            with self.assertRaises(ValueError):p.replay(root,path,adapter())
