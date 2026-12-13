"""Pinned-tokenizer integration and local diagnostic opt-in controls.

No model loading, training, genuine independent review or production release.
GPU receipt used here is synthetic and exists only in a temporary test directory.
"""
import json
import tempfile
from pathlib import Path

from training import aram_v2_four_theme_run as runner
from training import aram_v2_four_theme_prepare as prep
from training import aram_v2_production as production
from training import aram_v2_exp1 as trainer
from aram_runtime import protocol_sft as durable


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
    assert plan["approval_mode"]=="explicit_local_operator"
    assert plan["independent_review"]=="NOT PERFORMED"
    assert plan["validation_type"]=="open_reference_not_independently_authored"
    assert not (root/runner.APPROVAL_NAME).exists() and not (root/"gpu-preflight.json").exists()
    assert durable.digest(root/"train-candidate.jsonl")==prep.ROWS_HASH
    assert all(r["review"]=="fixture_only" for r in rows)
    runner.fault_check()
    rejects(lambda:runner.checked_rows(rows[:71],rows[:16],adapter))
    with tempfile.TemporaryDirectory(prefix="four-theme-direct-control-") as tmp:
        tmp=Path(tmp)
        workspace=tmp/"data";workspace.mkdir()
        for name in runner.FILES:
            (workspace/name).write_bytes((root/name).read_bytes())
        out=tmp/"run"
        receipt=workspace/"gpu-preflight.json"
        rejects(lambda:runner.authorize(workspace,out,approve=True,initial=True))
        report=dict(status="PASS",scope="load_and_forward_only_no_optimizer",
                    plan_sha256=durable.digest(workspace/"run-plan.json"),
                    revision=trainer.REVISION,identity={"fixture":"SYNTHETIC_TEST_ONLY"})
        production.write(receipt,report)
        runner.check_gpu_report(workspace,report["identity"])
        rejects(lambda:runner.check_gpu_report(workspace,{"fixture":"different"}))
        rejects(lambda:runner.authorize(workspace,out))
        rejects(lambda:runner.authorize(workspace,out,initial=True))
        assert not (workspace/runner.APPROVAL_NAME).exists()
        binding=runner.authorize(workspace,out,approve=True,initial=True)
        assert runner.authorize(workspace,out)==binding
        assert binding["production_release"] is False
        rejects(lambda:runner.authorize(workspace,tmp/"different-run"))
        out.mkdir()
        rejects(lambda:runner.authorize(workspace,out,approve=True,initial=True))
        production.write(receipt,dict(report,plan_sha256="0"*64))
        rejects(lambda:runner.authorize(workspace,out))
        production.write(receipt,report)
        p=workspace/"validation-reference.jsonl"
        original=p.read_bytes()
        p.write_bytes(original+b"\n")
        rejects(lambda:runner.load_bundle(workspace,adapter))
        rejects(lambda:runner.authorize(workspace,out))
        p.write_bytes(original)
        p=workspace/runner.APPROVAL_NAME
        original=p.read_bytes()
        production.write(p,dict(binding=binding,operator_opt_in=False))
        rejects(lambda:runner.authorize(workspace,out))
        p.write_bytes(original)
        assert runner.authorize(workspace,out)==binding
    result=dict(status="PASS",train=71,validation=16,
                native_encoding="PASS",split_isolation="PASS",real_cpu_fault_receipt="PASS",
                missing_opt_in_stale_tampered_wrong_run="REJECTED",
                explicit_local_opt_in_control="PASS",
                production_release=False,gpu="NOT RUN",actual_training=False)
    print("FOUR_THEME_RUN_CONTROL_PASS",json.dumps(result),flush=True)
    return result
