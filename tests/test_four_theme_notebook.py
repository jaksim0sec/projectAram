"""Check the shipped Colab notebook's Python syntax and execution boundaries."""
import ast
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class FourThemeNotebookTest(unittest.TestCase):
    def test_notebook_cells(self):
        path=ROOT/"notebooks/aram_v2_four_theme_run.ipynb"
        book=json.loads(path.read_text(encoding="utf-8"))
        code=["".join(c["source"]) for c in book["cells"] if c["cell_type"]=="code"]
        self.assertEqual(len(code),9)
        for i,cell in enumerate(code):
            # IPython's explicit dependency-install magic is not Python syntax.
            if cell.startswith("%pip install "):
                continue
            ast.parse(cell,filename=f"{path.name}:cell-{i}")
        joined="\n".join(code)
        self.assertIn("ACTION = 'prepare'",joined)
        self.assertIn("ENABLE_GPU_PREFLIGHT = False",joined)
        self.assertIn("ENABLE_GPU_PREFLIGHT or ACTION == 'probe'",joined)
        self.assertIn("--approve-initial-diagnostic",joined)
        self.assertNotIn("--policy",joined)
        self.assertNotIn("--fault-receipt",joined)
        self.assertNotIn("review-template",joined)
        self.assertNotIn("--bindings",joined)
        self.assertIn("ACCEPT_CHECKPOINT_INTERVAL = False",joined)
        self.assertIn("a015cd1ed029620eb7c5d11c82a44e4e0bc750d3",joined)
        probe=next(c for c in code if "PROBE_RECORD = " in c)
        self.assertLess(probe.index("PROBE_RECORD.open('x'"),probe.index("subprocess.run(TRAIN+['--execute','--recovery-probe']"))
        self.assertIn("verify_checkpoint(5)",probe)
        resume=next(c for c in code if "if ACTION == 'resume':" in c)
        self.assertIn("previous['session_id']!=KERNEL_SESSION_ID",resume)
        self.assertIn("['--execute','--resume']",resume)
        self.assertIn("verify_checkpoint(10)",resume)
        evaluation=next(c for c in code if "EVAL+['--compare']" in c)
        self.assertIn("for mode in ('base','adapted')",evaluation)
        self.assertIn("EVAL+['--mode',mode]",evaluation)
        self.assertIn("EVAL+['--compare']",evaluation)
