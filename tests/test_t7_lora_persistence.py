"""CPU-only persistence tests; no model or sealed data required."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("t7_lora", Path(__file__).resolve().parents[1] /
    "data/candidates/p02-r1/t7_lora.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class T7Persistence(unittest.TestCase):
    def test_identity_and_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "run"
            m.open_run(p, {"id": 1}, True)
            m.open_run(p, {"id": 1}, True)
            with self.assertRaises(SystemExit):
                m.open_run(p, {"id": 2}, True)
            with self.assertRaises(FileExistsError):
                m.open_run(p, {"id": 1}, False)
            stage = p / "before.json"
            with self.assertRaises(RuntimeError):
                m.cached_stage(stage, lambda: (_ for _ in ()).throw(RuntimeError()))
            self.assertFalse(stage.exists())
            self.assertEqual(m.cached_stage(stage, lambda: {"ok": 1}), {"ok": 1})
            self.assertEqual(m.cached_stage(stage, lambda: self.fail("recomputed")), {"ok": 1})

    def test_checkpoint_fallback_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def build(step):
                p = root / f"checkpoint-{step}"
                p.mkdir()
                for n in ("adapter_config.json", "adapter_model.safetensors", "optimizer.pt",
                          "scheduler.pt", "rng_state.pth", "scaler.pt"):
                    (p / n).write_bytes(b"fixture")
                m.atomic_json(p / "trainer_state.json", {"global_step": step})
                m.seal_files(p)
                return p
            a, b, c = (build(i) for i in (5, 10, 15))
            (c / "optimizer.pt").write_bytes(b"corrupt")
            partial = root / "checkpoint-20"
            partial.mkdir()
            self.assertEqual(m.checkpoints(root, True), [a, b])
            self.assertEqual(m.checkpoints(root, True, discard_invalid=True), [a, b])
            self.assertFalse(c.exists())
            self.assertFalse(partial.exists())
            self.assertEqual(sorted(p.name for p in (root / m.QUARANTINE).iterdir()), ["checkpoint-15.0", "checkpoint-20.0"])
            (b / "scaler.pt").unlink()
            self.assertEqual(m.checkpoints(root, True), [a])


    def test_invalid_checkpoints_are_quarantined_not_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            partial = root / "checkpoint-5"
            partial.mkdir()
            (partial / "optimizer.pt").write_bytes(b"half")
            self.assertEqual(m.checkpoints(root, False, discard_invalid=True), [])
            self.assertFalse(partial.exists())
            self.assertEqual((root / m.QUARANTINE / "checkpoint-5.0" / "optimizer.pt").read_bytes(), b"half")
            partial.mkdir()
            m.checkpoints(root, False, discard_invalid=True)
            self.assertTrue((root / m.QUARANTINE / "checkpoint-5.1").is_dir())

    def test_durable_output_guard(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("ARAM_DURABLE_OUTPUT_ROOT")
            try:
                os.environ.pop("ARAM_DURABLE_OUTPUT_ROOT", None)
                if not os.path.ismount("/content/drive"):
                    with self.assertRaises(SystemExit):
                        m.require_durable_output(Path("/content/drive/MyDrive/run"))
                with self.assertRaises(SystemExit):
                    m.require_durable_output(Path(tmp) / "run")
                os.environ["ARAM_DURABLE_OUTPUT_ROOT"] = str(Path(tmp) / "missing-root")
                with self.assertRaises(SystemExit):
                    m.require_durable_output(Path(tmp) / "missing-root" / "run")
                os.environ["ARAM_DURABLE_OUTPUT_ROOT"] = tmp
                m.require_durable_output(Path(tmp) / "run")
                with self.assertRaises(SystemExit):
                    m.require_durable_output(Path(tmp) / ".." / "elsewhere")
            finally:
                if old is None:
                    os.environ.pop("ARAM_DURABLE_OUTPUT_ROOT", None)
                else:
                    os.environ["ARAM_DURABLE_OUTPUT_ROOT"] = old

    def test_checkpointing_guard(self):
        from types import SimpleNamespace as NS
        ok = dict(save_strategy="steps", save_steps=m.SAVE_STEPS, save_total_limit=None, save_only_model=False)
        m.require_checkpointing(NS(**ok))
        for bad in ({"save_strategy": "no"}, {"save_strategy": "epoch"}, {"save_steps": 500},
                    {"save_total_limit": 1}, {"save_only_model": True}):
            with self.assertRaises(SystemExit):
                m.require_checkpointing(NS(**(ok | bad)))
