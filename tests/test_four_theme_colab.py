"""Drive EEXIST regression tests without requiring a GPU or Drive."""
import errno
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from aram_runtime import protocol_sft as durable
from training.aram_v2_four_theme_colab import compatible_writer


class DriveReportCollisionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name) / "run"
        self.run.mkdir()
        self.writer = compatible_writer(durable.atomic_json, self.run)

    def test_identical_report_is_reused(self):
        report = self.run / "export-report.json"
        durable.atomic_json(report, {"step": 5})
        with patch("os.replace", side_effect=AssertionError("unexpected rewrite")):
            self.writer(report, {"step": 5})
        self.assertEqual(json.loads(report.read_text()), {"step": 5})

    def test_existing_report_collision_preserves_old_bytes(self):
        report = self.run / "started.json"
        durable.atomic_json(report, {"checkpoint": None})
        old = report.read_bytes()
        checkpoint = self.run / "trainer" / "checkpoint-5"
        checkpoint.mkdir(parents=True)
        sentinel = checkpoint / "adapter_model.safetensors"
        sentinel.write_bytes(b"checkpoint")
        replace = os.replace

        def refuse_existing(src, dst):
            if Path(dst).exists():
                raise FileExistsError(errno.EEXIST, "simulated Drive collision", str(dst))
            return replace(src, dst)

        with patch("os.replace", side_effect=refuse_existing):
            self.writer(report, {"checkpoint": "checkpoint-5"})
        self.assertEqual(json.loads(report.read_text()), {"checkpoint": "checkpoint-5"})
        archives = list((self.run.parent / "run-metadata-history").glob("started.json-*.json"))
        self.assertEqual(len(archives), 1)
        self.assertEqual(archives[0].read_bytes(), old)
        self.assertEqual(sentinel.read_bytes(), b"checkpoint")

    def test_identity_never_uses_fallback(self):
        identity = self.run / "run-identity.json"
        durable.atomic_json(identity, {"pin": "original"})
        old = identity.read_bytes()
        with patch("os.replace", side_effect=FileExistsError(errno.EEXIST, "exists")):
            with self.assertRaises(FileExistsError):
                self.writer(identity, {"pin": "different"})
        self.assertEqual(identity.read_bytes(), old)
        self.assertFalse((self.run.parent / "run-metadata-history").exists())

    def test_unrelated_io_error_propagates(self):
        report = self.run / "started.json"
        durable.atomic_json(report, {"checkpoint": None})
        with patch("os.replace", side_effect=PermissionError(errno.EACCES, "denied")):
            with self.assertRaises(PermissionError):
                self.writer(report, {"checkpoint": "checkpoint-5"})
        self.assertEqual(json.loads(report.read_text()), {"checkpoint": None})

    def test_install_failure_restores_previous_report(self):
        report = self.run / "started.json"
        durable.atomic_json(report, {"checkpoint": None})
        old = report.read_bytes()
        rename = os.rename

        def fail_install(src, dst):
            if Path(src).suffix == ".tmp":
                raise OSError(errno.EIO, "simulated installation failure")
            return rename(src, dst)

        with patch("os.replace", side_effect=FileExistsError(errno.EEXIST, "exists")), patch("os.rename", side_effect=fail_install):
            with self.assertRaises(OSError):
                self.writer(report, {"checkpoint": "checkpoint-5"})
        self.assertEqual(report.read_bytes(), old)


if __name__ == "__main__":
    unittest.main()
