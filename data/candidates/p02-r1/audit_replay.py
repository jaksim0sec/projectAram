"""P02-R1 immutable candidate audit; no training or acceptance."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from secrets import SystemRandom, token_hex
from unittest.mock import patch
import argparse
import json
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from aram_runtime.dataset_v1 import replay, replay_batch, fingerprint
from aram_runtime.loop import Runtime
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
ARCHIVES = {
    "aram-p02-gpt-repaired-r1.zip": ("417920a35fe171fd5ff951661808048c5ebc27e63e063251359162bb57695e3e", 200),
    "aram-p02-claude-repaired-r1.zip": ("6999ef633f2a4e22c4ff5fca57e4a588ffd2dcbdcbad6ffc048ca98827a75fec", 50),
}
def read_jsonl(z, name):
    return [json.loads(line) for line in z.read(name).splitlines() if line.strip()]


def review_packets(content, replayed):
    packet_id = token_hex(16)
    calls = []
    calls_by_turn = {}
    for row in replayed["rows"]:
        call = {"turn_index": row["turn_index"], "call_index": row["call_index"],
                "prompt": row["flat"]["prompt"], "completion": row["flat"]["completion"]}
        calls.append(call)
        calls_by_turn.setdefault(row["turn_index"], []).append(call)
    claims = content["claims"]
    claim_turns = sorted({claim["turn"] for claim in claims})
    return {
        "judge": {"packet_id": packet_id, "register": content["register"], "calls": calls},
        "fact-verifier": {"packet_id": packet_id, "claims": claims,
                          "calls": [call for turn in claim_turns for call in calls_by_turn[turn]]},
        "coordinator": {"packet_id": packet_id, "episode_id": content["episode_id"],
                        "producer_id": content["producer_id"], "family_id": content["family_id"],
                        "group_id": content["group_id"], "world_law_id": content["world_law_id"],
                        "topic": content["topic"], "split": content["split"],
                        "plan_digest": content["plan_digest"], "content_digest": fingerprint(content),
                        "replay_digest": fingerprint(replayed), "targets": content["targets"],
                        "skeleton": content["skeleton"]},
    }


def write_review_packets(directory, packets):
    directory.mkdir()
    rng = SystemRandom()
    for role in ("judge", "fact-verifier", "coordinator"):
        records = [packet[role] for packet in packets]
        rng.shuffle(records)
        with (directory / f"{role}.jsonl").open("x", encoding="utf-8") as output:
            for record in records:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")


def apply_r2(plan, content, revision):
    if (revision["r1_plan_digest"] != fingerprint(plan)
            or revision["r1_content_digest"] != fingerprint(content)):
        raise ValueError(f"R2 base digest mismatch: {plan['episode_id']}")
    updates = revision["content_updates"]
    if not updates.keys() <= {"claims", "targets", "skeleton"}:
        raise ValueError(f"R2 would change an assignment field: {plan['episode_id']}")
    turn_index, call_index = revision["turn_index"], revision["call_index"]
    if not 0 <= turn_index < len(plan["turns"]) or not 1 <= call_index <= len(plan["turns"][turn_index]["calls"]):
        raise ValueError(f"R2 call location out of range: {plan['episode_id']}")
    speech = revision.get("replacement_speech")
    if speech is not None:
        plan = deepcopy(plan)
        turn = plan["turns"][turn_index]
        if (call_index != len(turn["calls"]) or len(turn["expected_speech"]) != 1
                or turn["calls"][-1] != "@say " + turn["expected_speech"][0]):
            raise ValueError(f"R2 requires a final inline @say: {plan['episode_id']}")
        turn["calls"][-1] = "@say " + speech
        turn["expected_speech"] = [speech]
    return plan, content | updates | {"plan_digest": fingerprint(plan)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="?")
    parser.add_argument("--review-packets", type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--r2", action="store_true", help="Apply the registered R2 revisions in memory")
    args = parser.parse_args()
    if args.review_packets is not None and args.review_packets.exists():
        parser.error("--review-packets requires a new directory")
    report_path = args.report or Path(f"p02-{'r2' if args.r2 else 'r1'}-replay-report.json")
    revisions = {}
    if args.r2:
        revision_bytes = (HERE / "r2-revisions.json").read_bytes()
        records = json.loads(revision_bytes)
        revisions = {record["episode_id"]: record for record in records}
        if not revisions or len(revisions) != len(records):
            raise ValueError("Empty or duplicate R2 revision records")
    revised_count = len(revisions)
    schemas = [Draft202012Validator(json.loads((ROOT / "docs/architecture/dataset-v1" / name).read_text()))
               for name in ("episode.schema.json", "content.schema.json")]
    for v in schemas:
        v.check_schema(v.schema)
    plans, rows, archive_results = [], [], []
    review_inputs = []
    seen, groups, worlds, transcripts = set(), {}, {}, {}
    conflicts = []
    for name, (digest, count) in ARCHIVES.items():
        path = HERE / name
        actual = sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError(f"Archive digest mismatch: {name} {actual}")
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None:
                raise ValueError(f"ZIP CRC failure: {name}")
            pp = read_jsonl(z, "plans.jsonl")
            cc = read_jsonl(z, "content.jsonl")
        if len(pp) != count or len(cc) != count:
            raise ValueError(f"Incorrect count: {name}")
        by_id = {c["episode_id"]: c for c in cc}
        if len(by_id) != count or set(by_id) != {p["episode_id"] for p in pp}:
            raise ValueError(f"Sidecar identity mismatch: {name}")
        archive_results.append({"file": name, "sha256": actual, "count": count, "integrity": "PASS"})
        for p in pp:
            eid = p["episode_id"]
            c = by_id[eid]
            revision = revisions.pop(eid, None)
            if revision is not None:
                p, c = apply_r2(p, c, revision)
            row = {"episode_id": eid, "archive": name, "schema": "PASS", "identity_digest": "PASS",
                   "runtime": "NOT_RUN", "split": "NOT_RUN", "errors": []}
            rows.append(row)
            plans.append(p)
            for validator, obj, label in zip(schemas, (p, c), ("plan", "sidecar")):
                for error in validator.iter_errors(obj):
                    row["schema"] = "FAIL"
                    row["errors"].append({"gate": "schema", "field": label + "." + ".".join(map(str, error.path)), "detail": error.message})
            for k in ("episode_id", "group_id", "world_id"):
                if c.get(k) != p.get(k):
                    row["identity_digest"] = "FAIL"
                    row["errors"].append({"gate": "identity", "field": k})
            if c.get("plan_digest") != fingerprint(p):
                row["identity_digest"] = "FAIL"
                row["errors"].append({"gate": "digest", "field": "plan_digest"})
            if eid in seen:
                conflicts.append({"episode_id": eid, "kind": "duplicate_episode"})
            seen.add(eid)
            for table, key, value, kind in (
                (groups, p["group_id"], c["split"], "group_split"),
                (worlds, p["world_id"], p["group_id"], "world_group"),
                (transcripts, fingerprint([t["user"].strip() for t in p["turns"]]), p["group_id"], "transcript_group"),
            ):
                if table.setdefault(key, value) != value:
                    conflicts.append({"episode_id": eid, "kind": kind, "key": key})
            if row["schema"] != "PASS" or row["identity_digest"] != "PASS":
                continue
            calls = []
            original = Runtime.run
            def trace(self, *args, **kwargs):
                result = original(self, *args, **kwargs)
                calls.append(result)
                return result
            try:
                with patch.object(Runtime, "run", trace):
                    result = replay(p)
                row["runtime"] = "PASS"
                row["rows"] = len(result["rows"])
                row["replay_digest"] = fingerprint(result)
                actual_split = result["metadata"]["split"]
                row["split"] = "PASS" if actual_split == c["split"] else "FAIL"
                if row["split"] == "FAIL":
                    row["errors"].append({"gate": "split", "assigned": c["split"], "actual": actual_split})
                if args.review_packets is not None:
                    review_inputs.append((c, result))
            except Exception as exc:
                row["runtime"] = "FAIL"
                info = {"gate": "replay", "detail": str(exc), "exception": type(exc).__name__}
                if calls:
                    last = calls[-1]
                    turn = len(calls) - 1
                    info.update(turn_index=turn, status=last.get("status"), runtime_error=last.get("error"),
                                calls=last.get("calls"), expected_calls=len(p["turns"][turn]["calls"]),
                                speech=last.get("speech"), expected_speech=p["turns"][turn]["expected_speech"])
                row["errors"].append(info)
    if revisions:
        raise ValueError(f"R2 revision IDs missing from archives: {sorted(revisions)}")
    batch = "NOT_RUN"
    batch_error = None
    if all(r["runtime"] == "PASS" for r in rows):
        try:
            replay_batch(plans)
            batch = "PASS"
        except Exception as exc:
            batch = "FAIL"
            batch_error = str(exc)
    gates = {k: dict(Counter(r[k] for r in rows)) for k in ("schema", "identity_digest", "runtime", "split")}
    summary = {"commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
               "episodes": len(rows), "archives": archive_results, "gates": gates,
               "batch": batch, "batch_error": batch_error, "group_world_transcript_conflicts": conflicts,
               "replay_rows": sum(r.get("rows", 0) for r in rows),
               "accepted": 0, "semantic_review": "NOT_RUN", "source_verification": "NOT_RUN",
               "tokenizer": "NOT_RUN", "training": "NOT_RUN"}
    if args.r2:
        summary.update(candidate_revision="R2", revised_episodes=revised_count,
                       revision_file_sha256=sha256(revision_bytes).hexdigest())
    report = {"summary": summary, "episodes": rows}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("P02_SUMMARY " + json.dumps(summary, ensure_ascii=False), flush=True)
    for row in rows:
        if row["errors"]:
            print("P02_FAILURE " + json.dumps(row, ensure_ascii=False), flush=True)
    failed = bool(conflicts) or batch != "PASS" or any(any(r[k] != "PASS" for k in gates) for r in rows)
    if args.review_packets is not None and not failed:
        packets = [review_packets(content, replayed) for content, replayed in review_inputs]
        write_review_packets(args.review_packets, packets)
        print(f"P02_REVIEW_PACKETS {len(packets)}")
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())
