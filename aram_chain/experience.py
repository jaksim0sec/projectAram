"""Bounded, disposable experience projection. No model, index or external I/O."""
import json
from heapq import heappush, heapreplace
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


def word_field_citations(state, obj):
    """Recover only provenance whose version and field assignment are known."""
    from copy import deepcopy
    fields = obj["fields"]
    if obj.get("experience_citation_version")==obj["version"]:
        rows = obj.get("experience_field_citations")
        if rows is not None:
            return {f:deepcopy(rows.get(f)) for f in fields}
        if obj["version"]==1 and obj.get("experience_citations") is not None:
            # At creation, the existing grammar shares explicit basis across fields.
            return {f:deepcopy(obj["experience_citations"]) for f in fields}
    if obj["version"]==1 and "experience_citation_version" not in obj and all(
        state["objects"].get(k,{}).get("kind")=="authored_meaning" for k in obj.get("basis",[])):
        return {f:[] for f in fields}
    return {f:None for f in fields}


def merge_field_citations(fields):
    """Whole-word eligibility requires all field provenance to be available."""
    if any(rows is None for rows in fields.values()):
        return None
    result = []
    seen = set()
    for rows in fields.values():
        for row in rows:
            identity = digest(row)
            if identity not in seen:
                result.append(row)
                seen.add(identity)
    return result


def dependencies(state, key):
    """Exact current dependency edges, or None when provenance is unavailable."""
    obj = state["objects"].get(key)
    if obj is None or obj.get("active") is False:
        return None
    kind = obj["kind"]
    if kind in ("memory", "word"):
        if obj["origin"] != "aram":
            return None
        if "experience_citation_version" not in obj:
            # A legacy unsourced interpretation is still an interpretation.
            return () if all(state["objects"].get(k, {}).get("kind") == "authored_meaning"
                             for k in obj.get("basis", [])) else None
        rows = obj.get("experience_citations")
        if obj["experience_citation_version"] != obj["version"] or rows is None:
            return None
        if not all(r.get("shown") == "full" and current(state, r.get("locator")) for r in rows):
            return None
    elif kind == "action_result":
        rows = obj.get("experience_results")
        if rows is None or not all(current(state, r.get("locator")) for r in rows):
            return None
    else:
        return ()
    return tuple(dict.fromkeys(r["locator"][0] for r in rows))


def provenance_valid(state, key, memo=None):
    # Integrity traversal, not associative retrieval. Stale upstream versions
    # and cycles invalidate automatic source-linked descendants. Iterative to
    # avoid recursion depth failures in long histories; cache per snapshot.
    memo = {} if memo is None else memo
    visiting, edges = set(), {}
    stack = [(key, False)]
    while stack:
        k, done = stack.pop()
        if done:
            visiting.discard(k)
            memo[k] = memo.get(k, True) and all(memo.get(d, False) for d in edges[k])
        elif k not in memo:
            if k in visiting:
                memo[k] = False
                continue
            deps = dependencies(state, k)
            if deps is None:
                memo[k] = False
                continue
            visiting.add(k)
            edges[k] = deps
            stack.append((k, True))
            stack.extend((d, False) for d in reversed(deps) if d not in memo)
    return memo.get(key, False)


def eligible(state, key, memo=None):
    obj = state["objects"].get(key)
    if obj is None or key == state["frontier_id"] or obj.get("active") is False:
        return False
    kind = obj["kind"]
    if kind in ("note", "handoff"):
        return obj["origin"] == "aram"
    if kind in ("memory", "word", "action_result"):
        return provenance_valid(state, key, memo)
    return kind in ("material", "answer", "choice")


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


def rank_scores(state, excluded, cues, norm, grams, minimum):
    """Return the unchanged lexical RRF candidate scores and cue count."""
    if minimum is None:
        return {}, 0
    queries = []
    for cue in cues:
        q = norm(cue)
        if q and q not in [v[0] for v in queries]:
            queries.append((q, tuple(dict.fromkeys(filter(None, (norm(t) for t in cue.split())))), grams(q)))
    if not queries:
        return {}, 0
    lists = [[] for _ in queries]
    provenance = {}
    for key, obj in state["objects"].items():
        if key in excluded or not eligible(state, key, provenance):
            continue
        title, body = norm(obj["title"]), norm(obj["body"])
        titlegrams = grams(title)
        for i, (q, terms, qgrams) in enumerate(queries):
            hits = sum(t in title or t in body for t in terms)
            titlehits = sum(t in title for t in terms)
            score = 100*(q == title) + 40*(q in title) + 12*titlehits + 4*hits + 2*len(qgrams & titlegrams)
            if score >= minimum:
                candidate = (score, int(key), key)
                if len(lists[i]) < 16:
                    heappush(lists[i], candidate)
                elif candidate > lists[i][0]:
                    heapreplace(lists[i], candidate)
    scores = {}
    for items in lists:
        for pos, (_, _, key) in enumerate(sorted(items, reverse=True), 1):
            scores[key] = scores.get(key, 0.) + 1/(60+pos)
    return scores, len(queries)


def rank(state, excluded, cues, norm, grams, minimum):
    """Legacy lexical-only order is unchanged."""
    scores, _ = rank_scores(state, excluded, cues, norm, grams, minimum)
    return sorted(scores, key=lambda key: (scores[key], int(key)), reverse=True)


def combined_rank(state, excluded, cues, norm, grams, minimum, *, mode,
                  new=False, clock_mode="calls", assessment_mode="reviewed"):
    """One eligible lexical pool, fixed normalized RRF and bounded H/V deltas."""
    from . import dynamics
    scores, n = rank_scores(state, excluded, cues, norm, grams, minimum)
    if not n:
        return []
    p = dynamics.projection(state, new=new, clock_mode=clock_mode,
                            assessment_mode=assessment_mode)
    anchor = p["target"]
    related = anchor in scores
    if not related and anchor in excluded:
        # Test the same lexical gate with the mandatory anchor eligible, but
        # never duplicate its text in the selectable pool.
        related = anchor in rank_scores(state, excluded-{anchor}, cues,
                                        norm, grams, minimum)[0]
    rows = []
    for key, score in scores.items():
        base = min(1., score/(n/61.))
        delta = 0.
        if related and key == anchor and mode in ("conditioned", "h-only"):
            delta += .25*p["H"]
        if related and key == p["outcome"] and mode in ("conditioned", "v-only"):
            delta += min(.25, max(0., -p["V"])*.5)
        rows.append({"id":key,"base":base,"delta":delta,"score":base+delta})
    return sorted(rows, key=lambda row:(row["score"],int(row["id"])), reverse=True)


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
