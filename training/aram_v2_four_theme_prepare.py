"""Owner-selected four-theme pilot preparation, strictly non-training.

Recreate the frozen candidate rows from the actual Chain replay, check the
official tokenizer and retain the release/training holds. No weights loaded.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

from aram_chain import COGNITION_PROFILE, Policy, Generation, successor, require
from aram_runtime import protocol_sft as durable
from training import aram_v2_exp1 as trainer
from training import aram_v2_production as production

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/training/ARAM_V2_FOUR_THEME_CONTINUITY_REINFORCED.md"
SOURCE_HASH = "751113670d58d521e5d4a44a560a3fde75b1f4db98ef0906c903d8a77eb98428"
ROWS_HASH = "69ed0cc43d06eafb63e566135d3d5d9e2d987fff602f018e7b2a0b20bc182f13"
HISTORIES = tuple(f"{theme}-{letter}" for theme in ("06", "17", "24", "25") for letter in "ABCDE")
ASK_HISTORIES = {"24-C", "25-A", "25-C", "25-E"}
SETTINGS = dict(model=trainer.BASE, revision=trainer.REVISION, precision="fp16",
                rank=16, lora_alpha=32, lora_dropout=.05, lr=5e-5, accum=8,
                batch=1, steps=10, seed=42, max_length=4608,
                save_steps=durable.SAVE_STEPS, keep_checkpoints=durable.KEEP_CHECKPOINTS,
                target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"])
BLOCKERS = ["independent semantic review and signed source provenance",
            "five independently authored validation and five sealed histories",
            "new experiment-specific signed release and execution authorization",
            "actual GPU/Drive environment and first verified checkpoint resume"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def build_rows(replay, adapter):
    require(durable.digest(SOURCE) == SOURCE_HASH, "frozen source changed")
    require(replay["source_sha256"] == SOURCE_HASH and replay["status"] == "PASS"
            and replay["runtime"] == trainer.fingerprint(COGNITION_PROFILE)
            and replay["tokenizer_revision"] == trainer.REVISION
            and replay["training_authorized"] is False and not replay["history_errors"],
            "invalid replay identity")
    calls = replay["calls"]
    require(len(calls) == 71 and tuple(dict.fromkeys(c["history"] for c in calls)) == HISTORIES,
            "history allocation mismatch")
    seen, examples, rows, totals = set(), set(), [], []
    turns = {h: 0 for h in HISTORIES}
    for c in calls:
        hid, turn = c["history"], c["turn"]
        turns[hid] += 1
        require(turn == turns[hid], "nonconsecutive history")
        require(c["status"] == "PASS" and c["checks"] and all(x is True for x in c["checks"].values())
                and not c["errors"], "failed call")
        commands = successor.note_commands(Policy().commands + ("note",))
        if hid in ASK_HISTORIES:
            commands += ("ask",)
        row = dict(id=f"review/{hid}/{turn}", family=f"review/{hid}", role="cognition",
                   profile=COGNITION_PROFILE, encoding=successor.ENCODING,
                   commands=list(commands), messages=c["messages"], target=c["target"],
                   review="fixture_only", replay_sha256=sha(json.dumps(
                       [hid,turn,c["messages"],c["target"]],ensure_ascii=False).encode()))
        require(row["id"] not in seen and sha(compact(row["messages"])) not in examples,
                "duplicate candidate")
        seen.add(row["id"])
        examples.add(sha(compact(row["messages"])))
        encoded = trainer.encode(adapter, row, SETTINGS["max_length"], fixture=True)
        prefix = adapter.encode(row["messages"])
        n = len(prefix)
        suffix = encoded["input_ids"][n:]
        require(encoded["input_ids"][:n] == list(prefix)
                and encoded["labels"] == [-100]*n + suffix
                and adapter.decode_generated(suffix) == Generation(row["target"],True),
                "prefix/mask/completion mismatch")
        require(n == c["input_tokens"] and len(suffix) == c["target_tokens"],
                "replay token counts differ")
        rows.append(row)
        totals.append((n,len(suffix)))
    raw = b"".join(compact(r)+b"\n" for r in rows)
    require(sha(raw) == ROWS_HASH, "frozen candidate row hash mismatch")
    require(sum(n for n,m in totals)==44747 and sum(m for n,m in totals)==6291,
            "token exposure mismatch")
    return raw, totals


def write_once(path, data):
    if path.exists():
        require(path.is_file() and path.read_bytes() == data, "refuse overwrite of frozen artifact")
        return
    # Exclusive create prevents concurrent writers from silently overwriting.
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def prepare(replay_path, snapshot, output):
    adapter = production.load_production_adapter(snapshot)
    replay = json.loads(Path(replay_path).read_bytes())
    raw, totals = build_rows(replay, adapter)
    out = Path(output).resolve()
    out.mkdir(parents=True, exist_ok=True)
    plan = dict(schema="aram-four-theme-preparation-v1", experiment="four-theme-20-5-5-r2",
                owner_selected_train_histories=list(HISTORIES), candidate_rows=71,
                validation_slots=5, sealed_slots=5, actual_validation_histories=0,
                actual_sealed_histories=0, source_sha256=SOURCE_HASH, rows_sha256=ROWS_HASH,
                runtime=trainer.fingerprint(COGNITION_PROFILE),
                tokenizer_sha256=production.tokenizer_identity(),
                fixture_only=True, review_status="independent_review_pending",
                training_authorized=False, settings=SETTINGS, blockers=BLOCKERS)
    summary = dict(status="PASS", scope="candidate preparation only",
                   execution_status="BLOCKED", histories=20, rows=71,
                   source_sha256=SOURCE_HASH, rows_sha256=ROWS_HASH,
                   input_tokens=sum(n for n,m in totals), target_tokens=sum(m for n,m in totals),
                   max_sequence_tokens=max(n+m for n,m in totals),
                   all_prefix_loss_mask_roundtrips=True, settings=SETTINGS,
                   trainer_sha256=durable.digest(Path(trainer.__file__)),
                   persistence_sha256=durable.digest(Path(durable.__file__)),
                   blockers=BLOCKERS, actual_training=False)
    write_once(out/"train-candidate.jsonl",raw)
    write_once(out/"preparation-plan.json",compact(plan)+b"\n")
    write_once(out/"preparation-report.json",compact(summary)+b"\n")
    # Intentionally not a trainer manifest or released export.
    print("FOUR_THEME_PREP_PASS",json.dumps(summary,ensure_ascii=False),flush=True)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True)
    p.add_argument("--replay")
    args=p.parse_args()
    from huggingface_hub import snapshot_download
    snapshot=Path(snapshot_download(trainer.BASE,revision=trainer.REVISION,
                     allow_patterns=list(production.TOKENIZER_FILES)))
    require(snapshot.name==trainer.REVISION,"snapshot revision mismatch")
    if args.replay:
        prepare(args.replay,snapshot,args.output)
    else:
        sys.path.insert(0,str(ROOT/"tests"))
        from aram_v2_four_theme_replay import run
        with tempfile.TemporaryDirectory(prefix="aram-four-theme-") as temp:
            run(Path(temp),snapshot)
            prepare(Path(temp)/"four-theme-review-replay.json",snapshot,args.output)


if __name__ == "__main__":
    main()
