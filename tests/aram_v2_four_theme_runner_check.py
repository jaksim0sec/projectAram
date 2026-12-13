"""Pinned-tokenizer integration and fail-closed authorization controls.

Temporary test-only principals and simulated receipts never leave the temp
workspace; no actual model loading, training, or real authorization.
"""
import copy
import json
import tempfile
from pathlib import Path

from training import aram_v2_four_theme_run as runner
from training import aram_v2_four_theme_prepare as prep
from training import aram_v2_production as production
from training import aram_v2_exp1 as trainer
from aram_runtime import protocol_sft as durable
from test_aram_v2_approval import TestKeys


def rejects(fn):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError("negative control unexpectedly accepted")


def run(output,snapshot):
    output=Path(output)
    root=output/"four-theme-run-bundle"
    plan=runner.bundle(output/"four-theme-review-replay.json",
                       output/"four-theme-open-validation-reference-replay.json",snapshot,root)
    adapter=production.load_production_adapter(snapshot)
    actual,rows,encoded=runner.load_bundle(root,adapter)
    assert actual==plan and len(rows)==87
    assert len(encoded["train"])==71 and len(encoded["validation"])==16
    assert plan["training_authorized"] is False and plan["production_release"] is False
    assert plan["validation_type"]=="open_reference_not_independently_authored"
    assert not (root/"approvals").exists() and not (root/"gpu-preflight.json").exists()
    assert durable.digest(root/"train-candidate.jsonl")==prep.ROWS_HASH
    assert all(r["review"]=="fixture_only" for r in rows)
    rejects(lambda:runner.checked_rows(rows[:71],rows[:16],adapter))
    with tempfile.TemporaryDirectory(prefix="four-theme-auth-control-") as tmp:
        tmp=Path(tmp)
        workspace=tmp/"data";workspace.mkdir()
        for name in runner.FILES:
            (workspace/name).write_bytes((root/name).read_bytes())
        keys=TestKeys(workspace,tmp/"trust")
        authority=keys.authority
        out=tmp/"run"
        fault=tmp/"fault.json"
        # Explicitly synthetic evidence solely for testing signature binding.
        # These files and private keys are not returned in CI artifacts.
        production.write(fault,dict(status="PASS",trainer_sha256=durable.digest(Path(trainer.__file__)),
            persistence_sha256=durable.digest(Path(durable.__file__)),
            cases={k:"PASS" for k in ("sigkill","interrupted_save","corruption","fresh_process_resume","final_checkpoint_resume")}))
        production.write(workspace/"gpu-preflight.json",dict(status="SYNTHETIC_TEST_ONLY"))
        review=dict(decision="accepted",reviewer="fixture-reviewer",calls={
            r["id"]:dict(row_sha256=runner.hash_json(r),
                        criteria={k:dict(status="PASS",evidence="SYNTHETIC_TEST_ONLY")
                                  for k in production.CONTRACT["required_criteria"]}) for r in rows})
        production.write(workspace/"review.json",review)
        rejects(lambda:runner.authorize(workspace,authority,rows,out,fault))
        _,binding=runner.signing_binding(workspace,authority,rows,out,fault)
        (workspace/"approvals").mkdir()
        actors=dict(source="fixture-author",review="fixture-reviewer",audit="test-auditor",execute="test-owner")
        for stage,role in runner.STAGES:
            keys.sign(workspace/"approvals"/(stage+".json"),"four-theme-"+stage,actors[stage],binding)
        assert runner.authorize(workspace,authority,rows,out,fault)==binding
        rejects(lambda:runner.authorize(workspace,authority,rows,tmp/"different-run",fault))
        bad=copy.deepcopy(review)
        next(iter(bad["calls"].values()))["row_sha256"]="0"*64
        production.write(workspace/"review.json",bad)
        rejects(lambda:runner.authorize(workspace,authority,rows,out,fault))
        production.write(workspace/"review.json",review)
        p=workspace/"validation-reference.jsonl"
        p.write_bytes(p.read_bytes()+b"\n")
        rejects(lambda:runner.load_bundle(workspace,adapter))
        rejects(lambda:runner.authorize(workspace,authority,rows,out,fault))
    result=dict(status="PASS",train=71,validation=16,
                native_encoding="PASS",split_isolation="PASS",
                unsigned_stale_tampered_wrong_run="REJECTED",
                temporary_signature_binding="PASS",
                gpu="NOT RUN",actual_training=False)
    print("FOUR_THEME_RUN_CONTROL_PASS",json.dumps(result),flush=True)
    return result
