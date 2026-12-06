"""RUNTIME-001/T7: verify the sealed P02 test archive and export evaluation-only rows.

The sealed test is authored separately for the ten reserved holdout topics. It is never
training data and must not be used for hyperparameter or prompt tuning. Rows stay unreviewed.
"""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import argparse
import json
import zipfile

from audit_replay import HERE, ROOT, read_jsonl
from aram_runtime.dataset_v1 import fingerprint, replay
from jsonschema import Draft202012Validator

PER_TOPIC = 5
REVIEW = {"candidate_status": "SEALED_TEST_UNREVIEWED", "approved": False, "use": "evaluation_only",
          "independent_judge": "NOT_RUN", "independent_fact_verifier": "NOT_RUN"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("export", type=Path, help="existing t7_export.py output directory (sft-test.jsonl is added)")
    ap.add_argument("--expect-sha256", required=True)
    args = ap.parse_args()
    raw = args.archive.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != args.expect_sha256:
        raise SystemExit(f"sealed archive digest mismatch: {digest}")
    with zipfile.ZipFile(args.archive) as z:
        if z.testzip() is not None:
            raise SystemExit("ZIP CRC failure")
        plans, contents = read_jsonl(z, "plans.jsonl"), read_jsonl(z, "content.jsonl")
    schemas = [Draft202012Validator(json.loads((ROOT / "docs/architecture/dataset-v1" / n).read_text()))
               for n in ("episode.schema.json", "content.schema.json")]
    reserved = {t for ts in json.loads((HERE / "r2-holdout-topics.json").read_text())["reserved_test_topics"].values() for t in ts}
    manifest = json.loads((args.export / "manifest.json").read_text())
    trainval = [json.loads(l) for s in ("train", "validation")
                for l in (args.export / f"sft-{s}.all.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    tv_groups = {r["provenance"]["group_id"] for r in trainval}
    tv_families = {r["provenance"]["family_id"] for r in trainval}
    tv_worlds = {r["provenance"]["world_law_id"] for r in trainval}
    by_id = {c["episode_id"]: c for c in contents}
    errors, rows, topics, lengths = [], [], Counter(), Counter()
    if len(by_id) != len(plans) or set(by_id) != {p["episode_id"] for p in plans}:
        raise SystemExit("sidecar identity mismatch")
    for p in plans:
        c = by_id[p["episode_id"]]
        e = [x.message for v, o in zip(schemas, (p, c)) for x in v.iter_errors(o)]
        if c["plan_digest"] != fingerprint(p): e.append("plan_digest")
        if c["split"] != "test" or c["topic"] not in reserved: e.append("split/topic")
        if {c["group_id"]} & tv_groups or {c["family_id"]} & tv_families or {c["world_law_id"]} & tv_worlds:
            e.append("lineage overlap with train/validation")
        result = replay(p)
        if result["metadata"]["split"] != "test": e.append("hash split is not test")
        if e: errors.append({"episode_id": p["episode_id"], "errors": e}); continue
        topics[c["topic"]] += 1
        n = len(p["turns"]); lengths["6-12" if n <= 12 else "13-32" if n >= 13 else "other"] += 1
        replay_digest = fingerprint(result)
        for r in result["rows"]:
            rows.append({"id": f"{p['episode_id']}/t{r['turn_index']}/c{r['call_index']}", "prompt": r["flat"]["prompt"],
                         "completion": r["flat"]["completion"], "wire": "flat-v1", "kind": r["kind"], "split": "test",
                         "review": REVIEW,
                         "provenance": {"candidate_revision": "P02-T7-SEALED", "archive": args.archive.name, "archive_sha256": digest,
                                        "episode_id": p["episode_id"], "producer_id": c["producer_id"], "group_id": p["group_id"],
                                        "family_id": c["family_id"], "world_id": p["world_id"], "world_law_id": c["world_law_id"],
                                        "topic": c["topic"], "turn_index": r["turn_index"], "call_index": r["call_index"],
                                        "row_digest": r["row_digest"], "plan_digest": c["plan_digest"],
                                        "content_digest": fingerprint(c), "replay_digest": replay_digest}})
    rows.sort(key=lambda x: (x["provenance"]["episode_id"], x["provenance"]["turn_index"], x["provenance"]["call_index"]))
    data = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows).encode()
    (args.export / "sft-test.sealed.jsonl").write_bytes(data)
    tv_keys = {fingerprint([r["prompt"], r["completion"]]) for r in trainval}
    exact_cross = sum(fingerprint([r["prompt"], r["completion"]]) in tv_keys for r in rows)
    gates = {"schema_identity_replay_split": "PASS" if not errors else "FAIL",
             "topic_quota": "PASS" if set(topics) == reserved and set(topics.values()) == {PER_TOPIC} else "FAIL",
             "turn_slices": "PASS" if lengths["6-12"] and lengths["13-32"] and not lengths["other"] else "FAIL",
             "lineage_overlap": "PASS" if not any("lineage" in x for e in errors for x in e["errors"]) else "FAIL",
             "exact_row_overlap_with_trainval": "PASS" if exact_cross == 0 else "FAIL"}
    sealed = {"archive": args.archive.name, "archive_sha256": digest, "episodes": len(plans), "rows": len(rows),
              "turns": sum(len(p["turns"]) for p in plans), "topics": dict(topics), "turn_slices": dict(lengths),
              "file": {"name": "sft-test.sealed.jsonl", "rows": len(rows), "bytes": len(data), "sha256": sha256(data).hexdigest()},
              "exact_row_overlap_with_trainval": exact_cross, "errors": errors, "gates": gates, "review": REVIEW,
              "policy": "evaluation only; never train, tune hyperparameters, select checkpoints or edit prompts on it"}
    manifest["sealed_test"] = sealed
    (args.export / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("P02_T7_SEALED " + json.dumps({k: v for k, v in sealed.items() if k != "errors"}, ensure_ascii=False))
    return int(any(v != "PASS" for v in gates.values()))


if __name__ == "__main__":
    raise SystemExit(main())
