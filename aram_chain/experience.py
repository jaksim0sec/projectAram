"""Bounded, disposable experience projection. No model, index or external I/O."""
import json
from hashlib import sha256


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def locator(key, obj):
    return (key, obj["version"], digest([obj["title"], obj["body"]]))


def current(state, value):
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        return False
    obj = state["objects"].get(value[0])
    return obj is not None and tuple(value) == locator(value[0], obj)


def eligible(state, key):
    obj = state["objects"].get(key)
    if obj is None or key == state["frontier_id"] or obj.get("active") is False:
        return False
    kind = obj["kind"]
    if kind in ("note", "handoff"):
        return obj["origin"] == "aram"
    if kind in ("memory", "word"):
        if obj["origin"] != "aram":
            return False
        if "experience_citation_version" in obj:
            if obj["experience_citation_version"] != obj["version"]:
                return False
            citations = obj.get("experience_citations")
            if citations is None:
                return False
            return all(c.get("shown") == "full" and current(state, c.get("locator"))
                       for c in citations)
        # Legacy unsourced interpretations remain interpretations. Historical
        # citations without exact versions cannot silently become grounded.
        return all(state["objects"].get(k, {}).get("kind") == "authored_meaning"
                   for k in obj.get("basis", []))
    if kind in ("material", "answer", "choice"):
        return True
    if kind == "action_result":
        rows = obj.get("experience_results")
        return rows is not None and all(current(state, r.get("locator")) for r in rows)
    return False


def group(state, key):
    obj = state["objects"][key]
    result = {key}
    for k in obj.get("parents", []):
        if state["objects"].get(k, {}).get("kind") == "generation":
            result.add(k)
    if obj["kind"] in ("memory", "word"):
        for c in obj.get("experience_citations") or []:
            if c.get("locator"):
                result.add(c["locator"][0])
    if obj["kind"] == "action_result":
        for c in obj.get("experience_results") or []:
            if c.get("locator"):
                result.add(c["locator"][0])
    if obj["kind"] == "choice":
        result.update(obj.get("selected", []))
    return result


def rank(state, excluded, cues, norm, grams, minimum):
    """RRF over up to four independent cues; threshold is operator research input."""
    if minimum is None:
        return []
    queries = []
    for cue in cues:
        q = norm(cue)
        if q and q not in [v[0] for v in queries]:
            queries.append((q, tuple(dict.fromkeys(filter(None, (norm(t) for t in cue.split())))), grams(q)))
    if not queries:
        return []
    lists = [[] for _ in queries]
    for key, obj in state["objects"].items():
        if key in excluded or not eligible(state, key):
            continue
        title, body = norm(obj["title"]), norm(obj["body"])
        titlegrams = grams(title)
        for i, (q, terms, qgrams) in enumerate(queries):
            hits = sum(t in title or t in body for t in terms)
            titlehits = sum(t in title for t in terms)
            score = 100*(q == title) + 40*(q in title) + 12*titlehits + 4*hits + 2*len(qgrams & titlegrams)
            if score >= minimum:
                lists[i].append((score, int(key), key))
    scores = {}
    for items in lists:
        for pos, (_, _, key) in enumerate(sorted(items, reverse=True)[:16], 1):
            scores[key] = scores.get(key, 0.) + 1/(60+pos)
    return sorted(scores, key=lambda key: (scores[key], int(key)), reverse=True)


def exposure(key, obj, shown, rendered, ref, purpose, *, known=True):
    return {"id": key, "locator": list(locator(key, obj)) if known else None,
            "shown": shown, "render_hash": digest(rendered), "ref": ref,
            "purpose": purpose}


def cited(offered, rows, refs):
    result = []
    order = {"title": 0, "excerpt": 1, "full": 2}
    for ref in refs:
        entry = offered[ref]
        matches = [r for r in rows if r["ref"] == ref and r["locator"] is not None
                   and r["locator"][:2] == [entry["id"], entry["version"]]]
        row = max(matches, key=lambda r: order[r["shown"]]) if matches else None
        result.append(dict(row) if row else {"id": entry["id"], "locator": None,
                                             "shown": "title", "ref": ref, "purpose": "unknown"})
    return result
