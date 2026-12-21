"""Read-only audit of actual receipts; never calls a model or creates a DB."""
from pathlib import Path
import sqlite3
import json
from collections import Counter


def report(path):
    uri=Path(path).resolve().as_uri()+"?mode=ro"
    with sqlite3.connect(uri,uri=True) as db:
        if db.execute("pragma application_id").fetchone()[0]!=0x41524D33:
            raise ValueError("Not an Aram V3 DB")
        attempts={}
        groups={}
        failures=Counter()
        for ident,kind,body in db.execute(
                "select id,kind,body from events where kind in ('attempt','exchange','flag') order by id"):
            try:
                item=json.loads(body)
            except ValueError:
                item={}
            if kind=="attempt":
                attempts[ident]=item
            elif kind=="exchange" and item.get("format")==2 and "attempt" in item:
                groups[item["attempt"]]=item
            elif kind=="flag":
                failures[item.get("failure",item.get("error",item.get("warning",body)))]+=1
        observed=[g["stats"] for g in groups.values()]
        cached=[(s["prompt_eval_cached_count"],s.get("prompt_eval_count",0)) for s in observed
                if type(s.get("prompt_eval_cached_count")) is int]
        exposed=sum(bool(a.get("recalled")) for a in attempts.values())
        return {"invocations":len(attempts),"committed":len(groups),
                "unknown_output_cost_allowance":sum(a["allowance"] for i,a in attempts.items() if i not in groups),
                "generated_tokens":sum(s.get("eval_count",0) for s in observed),
                "reported_prompt_tokens":sum(s.get("prompt_eval_count",0) for s in observed),
                "cache_reported_calls":len(cached),"cached_tokens":sum(x for x,_ in cached) if cached else None,
                "prompt_tokens_on_measured_calls":sum(y for _,y in cached) if cached else None,
                "context_rebases":sum(bool(g.get("rebased")) for g in groups.values()),
                "lesson_exposures":exposed,"flags":dict(failures)}
