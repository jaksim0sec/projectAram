"""RUNTIME-001/T7: embedding-based semantic duplicate check (CPU), no deletion.

Embeds episode user transcripts and per-call (request, completion) pairs with a pinned
multilingual embedding model, lists pairs above pre-registered thresholds, classifies them by
registered lineage, and applies recorded manual decisions. Similarity alone never removes a row.
"""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import json

MODEL = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
# Pre-registered 2026-12-06 before the first embedding run; do not tune after seeing results.
EPISODE_NEAR, EPISODE_REVIEW = 0.90, 0.85
ROW_NEAR, ROW_REVIEW = 0.95, 0.90
SHORT_SPEECH = 40  # both completions at most this many characters of speech -> short_formulaic
SPLITS = (("train", "sft-train.all.jsonl"), ("validation", "sft-validation.all.jsonl"), ("test", "sft-test.sealed.jsonl"))


def request_text(row):
    return json.loads(row["prompt"][-1]["content"])["event"]["requestText"]


def speech(row):
    c = row["completion"][0]["content"]
    return "\n".join(l[5:] if l.startswith("@say ") else l for l in c.splitlines() if not l.startswith("@") or l.startswith("@say "))


def embed(texts, batch=16, max_length=512):
    import torch
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModel.from_pretrained(MODEL, revision=REVISION).eval()
    out = []
    with torch.inference_mode():
        for i in range(0, len(texts), batch):
            enc = tok(texts[i:i + batch], padding=True, truncation=True, max_length=max_length, return_tensors="pt")
            v = model(**enc).last_hidden_state[:, 0]
            out.append(torch.nn.functional.normalize(v, dim=-1))
    return torch.cat(out)


def pairs(emb, keys, meta, near, review, short=None):
    import torch
    sim = emb @ emb.T
    idx = torch.triu_indices(len(keys), len(keys), 1)
    vals = sim[idx[0], idx[1]]
    sel = (vals >= review).nonzero().flatten().tolist()
    found = []
    for s in sel:
        a, b = idx[0][s].item(), idx[1][s].item()
        ma, mb = meta[keys[a]], meta[keys[b]]
        if ma["episode_id"] == mb["episode_id"]:
            continue
        if ma["group_id"] == mb["group_id"]:
            cls = "intended_contrast"
        elif ma["family_id"] == mb["family_id"]:
            cls = "same_family"
        elif short and short(keys[a]) and short(keys[b]):
            cls = "short_formulaic"
        else:
            cls = "substantive_candidate"
        found.append({"a": keys[a], "b": keys[b], "cosine": round(vals[s].item(), 4),
                      "band": "near" if vals[s].item() >= near else "review",
                      "splits": sorted({ma["split"], mb["split"]}), "cross_split": ma["split"] != mb["split"], "class": cls})
    return sorted(found, key=lambda p: -p["cosine"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("export", type=Path)
    ap.add_argument("--decisions", type=Path, help="recorded manual decisions for substantive candidates")
    args = ap.parse_args()
    rows = []
    for split, name in SPLITS:
        rows += [json.loads(l) for l in (args.export / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    meta, ep_req = {}, defaultdict(list)
    for r in rows:
        p = r["provenance"]
        m = {"episode_id": p["episode_id"], "group_id": p["group_id"], "family_id": p["family_id"], "split": r["split"]}
        meta[p["episode_id"]] = m
        meta[r["id"]] = m
        if p["call_index"] == 1:
            ep_req[p["episode_id"]].append((p["turn_index"], request_text(r)))
    eps = sorted(ep_req)
    ep_text = ["\n".join(t for _, t in sorted(ep_req[e])) for e in eps]
    row_ids = [r["id"] for r in rows]
    sp = {r["id"]: speech(r) for r in rows}
    row_text = [request_text(r) + "\n" + sp[r["id"]] for r in rows]
    ep_pairs = pairs(embed(ep_text, max_length=1024), eps, meta, EPISODE_NEAR, EPISODE_REVIEW)
    row_pairs = pairs(embed(row_text), row_ids, meta, ROW_NEAR, ROW_REVIEW, short=lambda k: len(sp[k]) <= SHORT_SPEECH)
    decisions = {}
    if args.decisions:
        for d in json.loads(args.decisions.read_text(encoding="utf-8")):
            decisions[(d["a"], d["b"])] = d
    pending = []
    for p in ep_pairs + row_pairs:
        if p["class"] == "substantive_candidate":
            d = decisions.get((p["a"], p["b"]))
            p["decision"] = d["decision"] if d else "PENDING"
            p["reason"] = d["reason"] if d else None
            if not d: pending.append(p)
    def summary(ps):
        return {"pairs": len(ps), "near": sum(p["band"] == "near" for p in ps),
                "by_class": dict(Counter(p["class"] for p in ps)),
                "cross_split_by_class": dict(Counter(p["class"] for p in ps if p["cross_split"])),
                "cross_split_by_splits": dict(Counter("/".join(p["splits"]) for p in ps if p["cross_split"]))}
    dup_cross = [p for p in ep_pairs + row_pairs if p["cross_split"] and p.get("decision") == "substantive_duplicate"]
    pend_cross = [p for p in pending if p["cross_split"]]
    gate = "PENDING" if pend_cross else ("FLAG" if dup_cross else "PASS")
    report = {"model": MODEL, "revision": REVISION,
              "thresholds": {"episode_near": EPISODE_NEAR, "episode_review": EPISODE_REVIEW,
                             "row_near": ROW_NEAR, "row_review": ROW_REVIEW, "short_speech_chars": SHORT_SPEECH},
              "units": {"episodes": len(eps), "rows": len(rows)},
              "episode": summary(ep_pairs), "row": summary(row_pairs),
              "decisions": {"recorded": len(decisions), "pending": len(pending), "pending_cross_split": len(pend_cross),
                            "substantive_duplicate_cross_split": len(dup_cross),
                            "by_decision": dict(Counter(p.get("decision") for p in ep_pairs + row_pairs if p["class"] == "substantive_candidate"))},
              "deleted": 0, "gate_semantic_cross_split": gate,
              "episode_pairs": ep_pairs, "row_pairs": row_pairs}
    data = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    (args.export / "semantic-dedup.json").write_text(data, encoding="utf-8")
    manifest_path = args.export / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["semantic_dedup"] = {k: v for k, v in report.items() if k not in ("episode_pairs", "row_pairs")} | \
        {"report": "semantic-dedup.json", "report_sha256": sha256(data.encode()).hexdigest()}
    manifest["gates"]["semantic_embedding_dedup"] = gate
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("P02_T7_SEMANTIC " + json.dumps(manifest["semantic_dedup"], ensure_ascii=False))
    return 0 if gate == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
