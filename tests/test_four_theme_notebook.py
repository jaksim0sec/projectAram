"""Execute notebook orchestration against controlled subprocess/storage fixtures."""
import ast
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]
PIN="a015cd1ed029620eb7c5d11c82a44e4e0bc750d3"
NOTEBOOK=ROOT/"notebooks/aram_v2_four_theme_run.ipynb"

def cells():
    return ["".join(c["source"]) for c in json.loads(NOTEBOOK.read_text())["cells"] if c["cell_type"]=="code"]

class FourThemeNotebookTest(unittest.TestCase):
    def test_notebook_cells(self):
        code=cells()
        self.assertEqual(len(code),5)
        for i,c in enumerate(code):
            if not c.startswith("%pip install "):
                ast.parse(c,filename=f"{NOTEBOOK.name}:cell-{i}")
        joined="\n".join(code)
        self.assertIn(PIN,joined)
        self.assertIn("eb2aea502269630e44f7e837192915e63f862cba",joined)
        self.assertIn("'training.aram_v2_four_theme_colab','run'",joined)
        self.assertIn("'training.aram_v2_four_theme_colab','evaluate'",joined)
        self.assertIn("direct-run-bundle-v2",joined)
        self.assertIn("fp16-r16-s42-10steps-direct-v2",joined)
        for old in ("ACTION =","ACCEPT_CHECKPOINT_INTERVAL","--policy","--fault-receipt","--bindings"):
            self.assertNotIn(old,joined)

    def exercise(self,step=None,elapsed=118.764,valid=True,probe_rc=-9,expect_error=False):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)/"run"
            record=run.parent/(run.name+"-probe-session.json")
            calls=[]
            checkpoints=set()
            def write(path,obj):
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(obj))
            def make_probe():
                write(run/"probe-sealed.json",{"step":5})
                if valid: checkpoints.add(5)
            if step is not None:
                make_probe()
                write(record,{"session_id":"previous","source_commit":PIN,"checkpoint_step":5,
                              "wall_seconds_including_setup":elapsed})
                if step==10: checkpoints.add(10)
            def fake_run(cmd,**kw):
                if "--recovery-probe" in cmd:
                    assert record.is_file()
                    calls.append("probe")
                    if probe_rc==-9: make_probe()
                    return SimpleNamespace(returncode=probe_rc)
                if "--resume" in cmd:
                    calls.append("resume")
                    checkpoints.add(10)
                    write(run/"training-complete.json",{"steps":10})
                    write(run/"recovery-observed.json",{"from":"checkpoint-5","to":10})
                elif "checkpoint-" in cmd[-1]:
                    n=int(cmd[-1].rsplit("-",1)[1])
                    if n not in checkpoints: raise subprocess.CalledProcessError(1,cmd)
                elif cmd[-1].endswith("/adapter"):
                    calls.append("seal")
                elif "--mode" in cmd or "--compare" in cmd:
                    calls.append(cmd[-1])
                return SimpleNamespace(returncode=0)
            fake=SimpleNamespace(run=fake_run,CalledProcessError=subprocess.CalledProcessError)
            drive=SimpleNamespace(flush_and_unmount=lambda:calls.append("flush"),
                                  mount=lambda path:calls.append("mount"))
            # Local files are real; only subprocess results and Colab mount are controlled.
            from unittest.mock import patch
            env=dict(RUN=run,Path=Path,SOURCE=ROOT,SOURCE_SHA=PIN,TRAIN=["train"],EVAL=["eval"],
                     sys=SimpleNamespace(executable="python"),os=os,json=json,uuid=uuid,time=time,
                     math=math,subprocess=fake,drive=drive)
            code=next(c for c in cells() if "def run_training():" in c)
            with patch("os.path.ismount",return_value=True):
                if expect_error:
                    with self.assertRaises((AssertionError,subprocess.CalledProcessError)):
                        exec(compile(code,"notebook-training","exec"),env)
                    self.assertNotIn("resume",calls)
                    return calls
                exec(compile(code,"notebook-training","exec"),env)
                self.assertEqual(json.loads((run/"training-complete.json").read_text())["steps"],10)
                self.assertTrue(record.exists())
                (run/"adapter").mkdir()
                (run/"adapter"/"adapter_model.safetensors").touch()
                write(run/"open-evaluation"/"comparison.json",{"counts":{},"reference_loss":{},
                      "semantic_acceptance":"NOT SCORED","pairs":[]})
                eval_code=next(c for c in cells() if "EVAL+['--compare']" in c)
                exec(compile(eval_code,"notebook-evaluation","exec"),env)
                return calls

    def test_fresh_probe_continues_and_evaluates(self):
        self.assertEqual(self.exercise(),["probe","flush","mount","resume","seal","base","adapted","--compare","flush"])

    def test_existing_five_steps_no_retraining(self):
        self.assertEqual(self.exercise(5),["flush","mount","resume","seal","base","adapted","--compare","flush"])

    def test_existing_ten_steps_no_probe(self):
        self.assertEqual(self.exercise(10),["flush","mount","resume","seal","base","adapted","--compare","flush"])

    def test_failed_probe_or_corrupt_checkpoint_stops(self):
        self.assertEqual(self.exercise(probe_rc=1,expect_error=True),["probe"])
        self.assertEqual(self.exercise(5,valid=False,expect_error=True),[])

    def test_interval_gate_is_automatic(self):
        self.assertEqual(self.exercise(5,elapsed=301,expect_error=True),[])
        self.assertEqual(self.exercise(5,elapsed=None,expect_error=True),[])
