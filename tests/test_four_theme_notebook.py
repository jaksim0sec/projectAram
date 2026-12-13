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
        self.assertNotIn("flush_and_unmount",joined)
        self.assertIn("sync_mounted_drive()",joined)
        self.assertIn("eb2aea502269630e44f7e837192915e63f862cba",joined)
        self.assertIn("'training.aram_v2_four_theme_colab','run'",joined)
        self.assertIn("'training.aram_v2_four_theme_colab','evaluate'",joined)
        self.assertIn("direct-run-bundle-v2",joined)
        self.assertIn("fp16-r16-s42-10steps-direct-v2",joined)
        for old in ("ACTION =","ACCEPT_CHECKPOINT_INTERVAL","--policy","--fault-receipt","--bindings"):
            self.assertNotIn(old,joined)

    def test_stale_mountpoint_files_are_preserved(self):
        from unittest.mock import patch
        setup=next(c for c in cells() if "def ensure_drive_mounted(" in c)
        node=next(n for n in ast.parse(setup).body if isinstance(n,ast.FunctionDef) and n.name=="ensure_drive_mounted")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"drive"
            p.mkdir()
            (p/"local-file").write_bytes(b"keep")
            mounts=[]
            def mount(path):
                self.assertEqual(list(Path(path).iterdir()),[])
                mounts.append(path)
            env=dict(Path=Path,os=os,drive=SimpleNamespace(mount=mount))
            exec(compile(ast.Module(body=[node],type_ignores=[]),"mount-helper","exec"),env)
            with patch("os.path.ismount",side_effect=lambda path:bool(mounts)):
                env["ensure_drive_mounted"](str(p))
                env["ensure_drive_mounted"](str(p))
            self.assertEqual(mounts,[str(p)])
            backups=list(p.parent.glob("drive-local-backup-*"))
            self.assertEqual(len(backups),1)
            self.assertEqual((backups[0]/"local-file").read_bytes(),b"keep")

    def test_retry_exact_colab_mountpoint_error(self):
        from unittest.mock import patch
        setup=next(c for c in cells() if "def ensure_drive_mounted(" in c)
        node=next(n for n in ast.parse(setup).body if isinstance(n,ast.FunctionDef) and n.name=="ensure_drive_mounted")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"drive"
            mounts=[]
            def mount(path):
                self.assertEqual(list(Path(path).iterdir()),[])
                mounts.append(path)
                if len(mounts)==1:
                    (p/"late-local-file").write_bytes(b"preserve")
                    raise ValueError("Mountpoint must not already contain files")
            env=dict(Path=Path,os=os,drive=SimpleNamespace(mount=mount))
            exec(compile(ast.Module(body=[node],type_ignores=[]),"mount-helper","exec"),env)
            with patch("os.path.ismount",side_effect=lambda path:len(mounts)==2):
                env["ensure_drive_mounted"](str(p))
            self.assertEqual(mounts,[str(p),str(p)])
            backups=list(p.parent.glob("drive-local-backup-*"))
            self.assertEqual(len(backups),1)
            self.assertEqual((backups[0]/"late-local-file").read_bytes(),b"preserve")

    def test_active_nested_mount_is_not_moved(self):
        from unittest.mock import patch
        setup=next(c for c in cells() if "def ensure_drive_mounted(" in c)
        node=next(n for n in ast.parse(setup).body if isinstance(n,ast.FunctionDef) and n.name=="ensure_drive_mounted")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"drive"
            p.mkdir()
            (p/"MyDrive").mkdir()
            env=dict(Path=Path,os=os,drive=SimpleNamespace(mount=lambda path:self.fail("unexpected mount")))
            exec(compile(ast.Module(body=[node],type_ignores=[]),"mount-helper","exec"),env)
            with patch("os.path.ismount",return_value=False), patch.object(Path,"read_text",return_value=f"1 2 0:1 / {p}/MyDrive rw - fuse drive rw"):
                with self.assertRaisesRegex(RuntimeError,"Active mount"):
                    env["ensure_drive_mounted"](str(p))
            self.assertTrue((p/"MyDrive").is_dir())
            self.assertFalse(list(p.parent.glob("drive-local-backup-*")))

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
                     math=math,subprocess=fake,drive=drive,ensure_drive_mounted=lambda:calls.append('mount'))
            code=next(c for c in cells() if "def run_training():" in c)
            with patch("os.path.ismount",return_value=True), patch("os.sync",side_effect=lambda:calls.append("sync")):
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

    def test_sync_refuses_disconnected_drive(self):
        from unittest.mock import patch
        code=next(c for c in cells() if "def sync_mounted_drive():" in c)
        node=next(n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name=="sync_mounted_drive")
        env=dict(os=os)
        exec(compile(ast.Module(body=[node],type_ignores=[]),"sync-helper","exec"),env)
        with patch("os.path.ismount",return_value=False), patch("os.sync") as sync:
            with self.assertRaises(AssertionError):
                env["sync_mounted_drive"]()
            sync.assert_not_called()

    def test_fresh_probe_continues_and_evaluates(self):
        self.assertEqual(self.exercise(),["probe","sync","resume","seal","base","adapted","--compare","sync"])

    def test_existing_five_steps_no_retraining(self):
        self.assertEqual(self.exercise(5),["sync","resume","seal","base","adapted","--compare","sync"])

    def test_existing_ten_steps_no_probe(self):
        self.assertEqual(self.exercise(10),["sync","resume","seal","base","adapted","--compare","sync"])

    def test_failed_probe_or_corrupt_checkpoint_stops(self):
        self.assertEqual(self.exercise(probe_rc=1,expect_error=True),["probe"])
        self.assertEqual(self.exercise(5,valid=False,expect_error=True),[])

    def test_interval_gate_is_automatic(self):
        self.assertEqual(self.exercise(5,elapsed=301,expect_error=True),[])
        self.assertEqual(self.exercise(5,elapsed=None,expect_error=True),[])
