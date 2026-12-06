"""RUNTIME-001/T7: P02-R2 candidate SFT export; no review, approval or training.

Replays the immutable R1 archives with the registered R2 overlay through the actual
runtime, cross-checks the audit report, runs exact and lexical near-duplicate checks,
split/holdout leakage checks, and writes deterministic training-format JSONL of the
model-visible flat prompts and completions. Every row stays UNREVIEWED / not approved.
"""
from pathlib import Path
from collections import Counter
from hashlib import sha256
from itertools import combinations
import argparse
import json
import subprocess
import unicodedata
import zipfile

from audit_replay import ARCHIVES, HERE, ROOT, apply_r2, read_jsonl
from aram_runtime.dataset_v1 import fingerprint, replay

# Pre-registered before the first T7 run (2026-12-06); do not tune after seeing results.
NEAR_DUP = 0.80      # char 3-gram Jaccard at or above: lexical near-duplicate
REVIEW_BAND = 0.60   # at or above (and below NEAR_DUP): listed for manual review
EXPECTED = {"episodes": 250, "call_rows": 1041, "train": 200, "validation": 50}
REVIEW = {"candidate_status": "REPAIRED_UNREVIEWED", "approved": False,
          "independent_judge": "SKIPPED_OWNER_WAIVER_P02_R2_PILOT_ONLY",
          "independent_fact_verifier": "SKIPPED_OWNER_WAIVER_P02_R2_PILOT_ONLY"}


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def grams(s, n=3):
    s = norm(s)
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))} if s else set()


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 1.0


def text_of(messages):
    return "\n".join(m["role"] + ":" + m["content"] for m in messages)


def near_pairs(items, split_of):
    """items: {episode_id: gram set}. Returns near-dup and review-band pairs with split relation."""
    near, band = [], []
    for a, b in combinations(sorted(items), 2):
        j = jaccard(items[a], items[b])
        if j >= REVIEW_BAND:
            rec = {"a": a, "b": b, "jaccard": round(j, 4), "cross_split": split_of[a] != split_of[b]}
            (near if j >= NEAR_DUP else band).append(rec)
    return near, band


def load():
    revision_bytes = (HERE / "r2-revisions.json").read_bytes()
    revisions = {r["episode_id"]: r for r in json.loads(revision_bytes)}
    episodes = []
    for name, (digest, count) in ARCHIVES.items():
        raw = (HERE / name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Archive digest mismatch: {name}")
        with zipfile.ZipFile(HERE / name) as z:
            if z.testzip() is not None:
                raise ValueError(f"ZIP CRC failure: {name}")
            plans, contents = read_jsonl(z, "plans.jsonl"), read_jsonl(z, "content.jsonl")
        if len(plans) != count:
            raise ValueError(f"Incorrect count: {name}")
        by_id = {c["episode_id"]: c for c in contents}
        for p in plans:
            c = by_id[p["episode_id"]]
            rev = revisions.pop(p["episode_id"], None)
            if rev is not None:
                p, c = apply_r2(p, c, rev)
            episodes.append((name, digest, p, c, rev is not None))
    if revisions:
        raise ValueError(f"R2 revision IDs missing from archives: {sorted(revisions)}")
    return episodes, sha256(revision_bytes).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path, help="new output directory")
    ap.add_argument("--audit-report", type=Path, help="p02-r2 audit_replay report to cross-check")
    args = ap.parse_args()
    if args.out.exists():
        ap.error("output directory must be new")
    episodes, revision_sha = load()
    audit = None
    if args.audit_report:
        audit = {r["episode_id"]: r for r in json.loads(args.audit_report.read_text())["episodes"]}
    holdout = json.loads((HERE / "r2-holdout-topics.json").read_text())
    reserved = {t for ts in holdout["reserved_test_topics"].values() for t in ts}

    rows, split_of, user_grams, completion_grams, mismatches = [], {}, {}, {}, []
    kinds, by_split, topics = Counter(), Counter(), {}
    for archive, archive_sha, p, c, revised in episodes:
        eid = p["episode_id"]
        result = replay(p)
        split = c["split"]
        if result["metadata"]["split"] != split:
            raise ValueError(f"split mismatch {eid}")
        split_of[eid] = split
        by_split[split] += 1
        topics[eid] = c["topic"]
        replay_digest = fingerprint(result)
        if audit is not None:
            a = audit.get(eid)
            if a is None or a.get("replay_digest") != replay_digest or a.get("rows") != len(result["rows"]):
                mismatches.append(eid)
        user_grams[eid] = grams("\n".join(t["user"] for t in p["turns"]))
        completion_grams[eid] = grams("\n".join(r["flat"]["completion"][0]["content"] for r in result["rows"]))
        for r in result["rows"]:
            kinds[r["kind"]] += 1
            rows.append({
                "id": f"{eid}/t{r['turn_index']}/c{r['call_index']}",
                "prompt": r["flat"]["prompt"], "completion": r["flat"]["completion"],
                "wire": "flat-v1", "kind": r["kind"], "split": split,
                "review": REVIEW,
                "provenance": {"candidate_revision": "P02-R2", "r2_revised_episode": revised,
                               "archive": archive, "archive_sha256": archive_sha,
                               "r2_revisions_sha256": revision_sha,
                               "episode_id": eid, "producer_id": c["producer_id"],
                               "group_id": p["group_id"], "family_id": c["family_id"],
                               "world_id": p["world_id"], "world_law_id": c["world_law_id"],
                               "topic": c["topic"], "turn_index": r["turn_index"],
                               "call_index": r["call_index"], "row_digest": r["row_digest"],
                               "plan_digest": c["plan_digest"], "content_digest": fingerprint(c),
                               "replay_digest": replay_digest}})
    rows.sort(key=lambda x: (x["split"], x["provenance"]["episode_id"],
                             x["provenance"]["turn_index"], x["provenance"]["call_index"]))

    # Row-level exact duplicates of model-visible text (normalized).
    key_of = lambda x: sha256((norm(text_of(x["prompt"])) + "\x00" + norm(text_of(x["completion"]))).encode()).hexdigest()
    first, within_dups, cross = {}, [], []
    seen_split = {}
    for x in rows:
        k = key_of(x)
        seen_split.setdefault(k, set()).add(x["split"])
        if (k, x["split"]) in first:
            within_dups.append({"id": x["id"], "duplicate_of": first[(k, x["split"])]})
        else:
            first[(k, x["split"])] = x["id"]
    cross_keys = {k for k, s in seen_split.items() if len(s) > 1}
    cross = sorted(first[(k, "train")] + " <-> " + first[(k, "validation")] for k in cross_keys)
    prompt_cross = {}
    for x in rows:
        prompt_cross.setdefault(sha256(norm(text_of(x["prompt"])).encode()).hexdigest(), set()).add(x["split"])
    prompt_cross_n = sum(1 for s in prompt_cross.values() if len(s) > 1)
    dup_ids = {d["id"] for d in within_dups}

    u_near, u_band = near_pairs(user_grams, split_of)
    c_near, c_band = near_pairs(completion_grams, split_of)
    topic_holdout_hits = sorted(e for e, t in topics.items() if t in reserved)
    split_topics = {s: {t for e, t in topics.items() if split_of[e] == s} for s in ("train", "validation")}

    args.out.mkdir()
    files = {}
    for split in ("train", "validation"):
        for variant, keep in (("all", lambda x: True), ("dedup", lambda x: x["id"] not in dup_ids)):
            name = f"sft-{split}.{variant}.jsonl"
            sel = [x for x in rows if x["split"] == split and keep(x)]
            data = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sel).encode()
            (args.out / name).write_bytes(data)
            files[name] = {"rows": len(sel), "episodes": len({x["provenance"]["episode_id"] for x in sel}),
                           "bytes": len(data), "sha256": sha256(data).hexdigest()}
    checks = {
        "episodes": len(episodes), "call_rows": len(rows), "row_kinds": dict(kinds),
        "episodes_by_split": dict(by_split),
        "rows_by_split": dict(Counter(x["split"] for x in rows)),
        "audit_cross_check_mismatches": mismatches if audit is not None else "NOT_RUN",
        "exact_row_dup_within_split": len(within_dups),
        "exact_row_dup_within_split_by_split": dict(Counter(x["split"] for x in rows if x["id"] in dup_ids)),
        "exact_row_cross_split": len(cross), "exact_prompt_cross_split": prompt_cross_n,
        "thresholds": {"near_dup_char3_jaccard": NEAR_DUP, "review_band": REVIEW_BAND},
        "user_transcript_near_dup": {"pairs": len(u_near), "cross_split": sum(p["cross_split"] for p in u_near),
                                     "review_band_pairs": len(u_band), "review_band_cross_split": sum(p["cross_split"] for p in u_band)},
        "completion_near_dup": {"pairs": len(c_near), "cross_split": sum(p["cross_split"] for p in c_near),
                                "review_band_pairs": len(c_band), "review_band_cross_split": sum(p["cross_split"] for p in c_band)},
        "holdout_reserved_topics": len(reserved), "holdout_topic_hits_in_candidates": len(topic_holdout_hits),
        "topics": {"train": len(split_topics["train"]), "validation": len(split_topics["validation"]),
                   "shared": len(split_topics["train"] & split_topics["validation"])},
        "sealed_test_episodes": 0,
    }
    gates = {
        "counts": "PASS" if (checks["episodes"], checks["call_rows"], by_split["train"], by_split["validation"]) ==
                  tuple(EXPECTED.values()) else "FAIL",
        "audit_cross_check": "NOT_RUN" if audit is None else ("PASS" if not mismatches else "FAIL"),
        "exact_cross_split_leakage": "PASS" if not cross else "FLAG",
        # Pre-registered: leakage gate uses user transcripts; completion similarity is reported only.
        "near_dup_cross_split_leakage": "PASS" if not any(p["cross_split"] for p in u_near) else "FLAG",
        "holdout_topic_leakage": "PASS" if not topic_holdout_hits else "FAIL",
        "semantic_embedding_dedup": "NOT_RUN", "independent_review": "SKIPPED_OWNER_WAIVER_PILOT_ONLY",
        "approved": 0,
    }
    manifest = {"task": "RUNTIME-001/T7",
                "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "format": "one call per line: prompt/completion chat messages (flat-v1, model-visible), completion-only loss",
                "review": REVIEW, "gates": gates, "checks": checks, "files": files,
                "holdout": {"status": holdout["reservation_status"], "reserved_topics": sorted(reserved),
                            "candidate_hits": topic_holdout_hits},
                "details": {"exact_row_cross_split": cross, "exact_row_dup_within_split": within_dups,
                            "user_transcript_near_dup": u_near, "user_transcript_review_band": u_band,
                            "completion_near_dup": c_near, "completion_review_band": c_band}}
    (args.out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for label in ("exact_row_cross_split", "user_transcript_near_dup"):
        for item in manifest["details"][label][:30]:  # full lists are in manifest.json
            print(f"P02_T7_{label.upper()} " + json.dumps(item, ensure_ascii=False), flush=True)
    print("P02_T7_FILES " + json.dumps(files, ensure_ascii=False), flush=True)
    print("P02_T7_CHECKS " + json.dumps(checks, ensure_ascii=False), flush=True)
    print("P02_T7_GATES " + json.dumps(gates, ensure_ascii=False), flush=True)
    return int(gates["counts"] != "PASS" or gates["audit_cross_check"] == "FAIL" or gates["holdout_topic_leakage"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
