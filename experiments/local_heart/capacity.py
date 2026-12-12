"""T7 feasibility checks. Read-only, no model writes or trained teacher required."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import json

import numpy as np


def _matrix(m):
    a = np.asarray(m,dtype=np.float64)
    if a.ndim!=2 or not a.size or not np.isfinite(a).all():
        raise ValueError("finite nonempty matrix required")
    return a


def _basis(m, tolerance):
    # Use an absolute cutoff on already-normalized residuals. Pure roundoff
    # after projection must not resurrect an exactly occupied subspace.
    if not m.size:
        return np.empty((0,m.shape[1]))
    _,s,v = np.linalg.svd(m,full_matrices=False)
    return v[s > tolerance]


def _unit(m):
    norm = np.linalg.norm(m,axis=1,keepdims=True)
    if (norm<=1e-14).any() or not np.isfinite(norm).all():
        raise ValueError("zero or invalid direction")
    return m/norm


def _away(x,q):
    return x - (x @ q.T) @ q


def protected_spaces(a, guards, tol=1e-9):
    """Return orthonormal rows for shared A, late protection, early protection.

    Only small row bases are formed. No d by d projector. With fixed output
    basis and a unit operator norm budget, ||R x|| bounds accessible change.
    """
    a,g = map(_matrix,(a,guards))
    if a.shape[1]!=g.shape[1] or not 0<tol<1:
        raise ValueError("incompatible dimensions or cutoff")
    u = _basis(_unit(a),tol)
    q = _basis(_unit(g),tol)
    # Late: only combinations already in row(A) and perpendicular to G.
    compressed_guards = _basis(q @ u.T,tol)
    late = _basis(_away(np.eye(len(u)),compressed_guards) @ u,tol)
    # Early: subtract the protected raw features before compression, then
    # re-orthonormalize so a change of scale does not masquerade as capacity.
    early = _basis(_away(u,q),tol)
    return u,late,early


def capacity(a,guards,probes,tol=1e-9):
    u,late,early = protected_spaces(a,guards,tol)
    g = _unit(_matrix(guards))
    x = _unit(_matrix(probes))
    if x.shape[1]!=g.shape[1]:
        raise ValueError("probe dimension mismatch")
    def metrics(r):
        return dict(rank=len(r),leak=float(np.linalg.norm(g@r.T,axis=1).max()),
                    reach=np.linalg.norm(x@r.T,axis=1).tolist())
    return dict(rank=len(u),late=metrics(late),early=metrics(early),
                containment=float(np.linalg.norm(_away(late,early))),
                unrestricted=np.linalg.norm(_away(x,_basis(g,tol)),axis=1).tolist())


def openings():
    from training.aram_v2_author import orders,draft
    for key,entry in sorted(orders("identity").items()):
        start = entry["opening"]
        src = dict(slot=key,seed=start["seed"],answers=None,turns=[dict(user=start["user"])])
        messages = draft(src)["next_ticket"]["messages"]
        yield key,messages


def without_self(messages):
    text = messages[-1]["content"]
    begin,end = "\n[Self]\n","\n\n[Memory]\n"
    if text.count(begin)!=1 or text.count(end)!=1:
        raise ValueError("unexpected ticket format")
    before,rest = text.split(begin)
    state,after = rest.split(end)
    return state,messages[:-1]+[dict(messages[-1],content=before+begin+end+after)]


def inventory():
    from training.aram_v2_author import orders,draft
    groups = defaultdict(lambda:defaultdict(list))
    for key,messages in openings():
        state,masked = without_self(messages)
        groups[json.dumps(masked,sort_keys=True)][state].append(key)
    # A mask can supply a mechanical comparator, never another lived history.
    repeated = defaultdict(list)
    for group in groups.values():
        for state,ids in group.items():
            if state:
                repeated[state].append(ids)
    masked_sets = [contexts for contexts in repeated.values() if len(contexts)>1]
    crossed = []
    for first,second in combinations(groups.values(),2):
        shared = sorted(first.keys() & second.keys())
        for a,b in combinations(shared,2):
            crossed.append([first[a],first[b],second[a],second[b]])
    root = Path(__file__).resolve().parents[2]/"data/candidates/cognition-v1"
    files = []
    for path in sorted(root.glob("*.json")):
        src = json.loads(path.read_text(encoding="utf-8"))
        evidence = draft(src)["evidence"]
        files.append(dict(slot=src["slot"],calls=len(evidence),targets=sum(
            bool(r["target"]) for r in evidence)))
    return dict(briefs=len(orders(None)),openings=sum(len(v) for d in groups.values()
                 for v in d.values()),contexts=len(groups),crossed=crossed,candidates=files,
                repeated_self=masked_sets,
                possible_masked_pairs=sum(len(v)*(len(v)-1)//2 for v in masked_sets))


if __name__ == "__main__":
    print(json.dumps(inventory(),indent=2))
