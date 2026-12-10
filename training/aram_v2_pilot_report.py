"""Read-only authoring inventory; signed release status is verified by the producer."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from training import aram_v2_production as p


def inventory(root):
    root=Path(root).resolve()
    # Provenance is checked by file bytes. These counts describe recorded
    # reviews; a claim in an unsigned review cannot approve an example.
    reviews=defaultdict(set)
    replays=defaultdict(list)
    faults=defaultdict(set)
    for path in (root/"replay").glob("*.json"):
        r=p.load(path)
        replays[r["source"]["sha256"]].append(p.artifact(root,path)["sha256"])
    for path in (root/"review").glob("*.json"):
        v=p.load(path)
        if "decision" in v and "source" in v and "replay" in v:
            reviews[(v["source"]["sha256"],v["replay"]["sha256"])].add(v["decision"])
    for folder in ("journal","quarantine"):
        for path in (root/folder).rglob("failure.json"):
            failure=p.load(path)
            if "source" in failure:
                faults[failure["source"]["sha256"]].add((failure.get("index"),failure.get("error_type")))
    items=[]
    totals=Counter()
    plan=p.load(root/"plan.json")
    splits={x["family"]:x["split"] for x in plan["split_manifest"]}
    for path in sorted((root/"source").glob("*.json")):
        s=p.load(path)
        digest=p.artifact(root,path)["sha256"]
        matches=replays.get(digest,[])
        decisions=set().union(*(reviews[(digest,h)] for h in matches))
        if len(matches)>1 or len(decisions)>1:status="conflicting_records"
        elif decisions:status="recorded_"+next(iter(decisions))
        elif matches:status="awaiting_review"
        elif faults[digest]:status="replay_failed"
        else:status="awaiting_replay"
        totals[status]+=1
        items.append(dict(id=s["trajectory_id"],revision=s["revision"],source_sha256=digest,
                          family=s["family"],split=splits.get(s["family"]),status=status,
                          distinct_failed_operations=len(faults[digest])))
    return {"source_revisions":len(items),"dispositions":dict(totals),"items":items,
            "authority":"inventory only; independently signed release verified separately"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    print(json.dumps(inventory(parser.parse_args().root),ensure_ascii=False,indent=2))
