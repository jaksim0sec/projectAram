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
            (b / "scaler.pt").unlink()
            self.assertEqual(m.checkpoints(root, True), [a])
