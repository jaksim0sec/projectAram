"""Colab-only filesystem compatibility for the pinned four-theme experiment.

Drive mounts can reject rename-over-existing with EEXIST. Keep the original
pinned trainer and its checkpoints/identity unchanged. Only mutable reports
inside the selected run are eligible for the fallback, under the runner's
existing writer lock. Preserve the prior report before installing a new one.
"""
import errno
import json
import os
from pathlib import Path
import sys
import uuid

MUTABLE = frozenset(("export-report.json","started.json","recovery-observed.json",
                     "train-history.json","training-complete.json","after.json"))

def report_path(path,run):
    rel=path.relative_to(run) if path.is_relative_to(run) else None
    if rel is None:
        return False
    if len(rel.parts)==1:
        return rel.name in MUTABLE
    return (rel.parts[0]=="open-evaluation" and
            (rel.parts==("open-evaluation","comparison.json") or
             (len(rel.parts)==3 and rel.parts[1] in ("base","adapted")
              and rel.name.endswith(".json"))))

def compatible_writer(original,run):
    run=Path(run).resolve()
    def write(path,value):
        path=Path(path).resolve()
        if not report_path(path,run):
            return original(path,value)
        expected=json.dumps(value,ensure_ascii=False,indent=2).encode("utf-8")
        if path.is_file() and path.read_bytes()==expected:
            return
        try:
            return original(path,value)
        except OSError as exc:
            if exc.errno!=errno.EEXIST or not path.is_file():
                raise
            # The old report is evidence, not disposable. Put its backup in
            # a sibling directory, never inside a sealed checkpoint/adapter.
            if path.read_bytes()==expected:
                return
            old=path.read_bytes()
            archive=run.parent/(run.name+"-metadata-history")
            archive.mkdir(exist_ok=True)
            suffix=uuid.uuid4().hex
            previous=archive/(path.name+"-"+suffix+".json")
            staged=path.with_name(path.name+"-"+suffix+".tmp")
            with staged.open("xb") as f:
                f.write(expected)
                f.flush()
                os.fsync(f.fileno())
            # Same mounted filesystem; unique target avoids EEXIST.
            os.rename(path,previous)
            if previous.read_bytes()!=old:
                raise RuntimeError("archived metadata differs; preserve evidence and stop")
            try:
                os.rename(staged,path)
            except BaseException:
                # Do not overwrite a concurrent or newly visible target.
                if not path.exists():
                    os.rename(previous,path)
                raise
            if path.read_bytes()!=expected:
                raise RuntimeError("metadata replacement verification failed")
            print("COLAB_METADATA_REPLACED",path, "prior report:",previous,flush=True)
    return write

def main():
    from training import aram_v2_four_theme_run as runner
    from training import aram_v2_four_theme_evaluate as evaluator
    from aram_runtime import protocol_sft as durable
    mode=sys.argv[1]
    args=sys.argv[2:]
    if mode not in ("run","evaluate") or "--output" not in args:
        raise SystemExit("Colab wrapper requires run/evaluate and --output")
    run=runner.mounted_path(args[args.index("--output")+1])
    durable.atomic_json=compatible_writer(durable.atomic_json,run)
    sys.argv=[sys.argv[0],*args]
    (runner.main if mode=="run" else evaluator.main)()

if __name__=="__main__":
    main()
