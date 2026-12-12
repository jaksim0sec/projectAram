"""Read-only matched contrasts. No token scores, likes, training or model writes."""
from dataclasses import dataclass
import numpy as np

from .fit import _project
from .revision import _assemble


@dataclass(frozen=True)
class Observation:
    group: str
    origin: str
    surface: str
    owner: object
    # Rows are focal and reference contexts. Columns are clean, state and sham.
    keys: np.ndarray         # only clean keys [2, intermediate]
    residuals: np.ndarray    # [2, 3, hidden]


def observe(heart, group, origin, surface, prompts):
    """Six matched token prefixes, ending at a shared decision boundary."""
    if heart._original is not None:
        raise ValueError("clean base required")
    if len(prompts) != 2 or any(len(row) != 3 for row in prompts):
        raise ValueError("two contexts, three arms")
    ids = [tuple(p) for row in prompts for p in row]
    if (any(not p for p in ids) or len(set(ids)) != 6
            or len({p[-1] for p in ids}) != 1):
        raise ValueError("distinct arms at a common boundary required")
    owner = heart._epoch
    keys, residuals = [], []
    for i, p in enumerate(ids):
        sample = heart.observe(list(p))
        if sample.owner is not owner:
            raise ValueError("changed base")
        if i % 3 == 0:
            keys.append(sample.key.numpy().copy())
        residuals.append(sample.residual.numpy().copy())
    return Observation(group, origin, surface, owner, np.stack(keys),
                       np.stack(residuals).reshape(2,3,-1))


def check_splits(*splits):
    """Fail closed on overlapping provenance or equal clean focal keys."""
    origins, keys, surfaces = set(), set(), set()
    owner = splits[0][0].owner if splits and splits[0] else None
    for rows in splits:
        if not rows or owner is None:
            raise ValueError("empty split or missing owner")
        for row in rows:
            if row.owner is not owner or not all(isinstance(v,str) and v.strip()
                    for v in (row.group,row.origin,row.surface)):
                raise ValueError("mixed base or missing provenance")
            if row.keys.ndim != 2 or row.keys.shape[0] != 2 or (
                    row.residuals.ndim != 3 or row.residuals.shape[:2] != (2,3)):
                raise ValueError("invalid observation shape")
            for m in (row.keys,row.residuals):
                norms = np.linalg.norm(m.astype(float), axis=-1)
                if not np.isfinite(norms).all() or np.min(norms) < 1e-10:
                    raise ValueError("invalid observation")
            key = (row.keys[0].astype(float) + 0.).tobytes()
            if row.origin in origins or row.surface in surfaces or key in keys:
                raise ValueError("duplicate origin, reused surface split or duplicate key")
            keys.add(key)
            origins.add(row.origin)
        surfaces.update(r.surface for r in rows)


def contrasts(rows):
    """Subtract shared state/sham offsets, then remove radial motion at clean RMSNorm."""
    r = np.stack([v.residuals for v in rows]).astype(float)
    common = r[:,:,1] - r[:,:,2]
    effect = common[:,0] - common[:,1]
    base = r[:,0,0]
    unit = base / np.linalg.norm(base,axis=1,keepdims=True)
    return effect - (unit*effect).sum(axis=1,keepdims=True)*unit


def estimate(rows, *, gain_limit, pooled=True, matched=True):
    """One leading response mode per group, or one T4 constraint per row for comparison."""
    if not 1 <= len(rows) <= 16:
        raise ValueError("1..16 measurements")
    check_splits(rows)
    x, guards = np.stack([r.keys for r in rows]).astype(float).transpose(1,0,2)
    r = np.stack([v.residuals[0] for v in rows]).astype(float)
    base = r[:,0]
    size = np.linalg.norm(base,axis=1)
    if matched:
        y = contrasts(rows)
    else:
        y = r[:,1] * (size/np.linalg.norm(r[:,1],axis=1))[:,None] - base
    if not np.isfinite(y).all() or np.any(np.linalg.norm(y,axis=1) > .12*size):
        raise ValueError("effect outside observation budget")
    ceiling = .5*np.median(size / np.linalg.norm(x,axis=1))
    names = [r.group for r in rows]
    if pooled:
        # For a group, project BOTH sides onto the leading left singular vector
        # of its effects. Opposite effects add evidence instead of averaging to zero.
        weights = []
        for name in dict.fromkeys(names):
            indices = np.flatnonzero(np.array(names) == name)
            if len(indices) < 2:
                raise ValueError("replicated observations required")
            block = y[indices]
            values, vectors = np.linalg.eigh(block @ block.T)
            if values[-1] <= 1e-18 or values[-1]-values[-2] <= 1e-6*values[-1]:
                raise ValueError("no identifiable leading response")
            w = np.zeros(len(rows))
            w[indices] = vectors[:,-1]
            weights.append(w)
        # Subtract the matched clean context before pooling.
        x = np.stack(weights) @ (x-guards)
        y = np.stack(weights) @ y
        names = tuple(dict.fromkeys(names))
    scale = np.linalg.norm(x,axis=1,keepdims=True)
    if np.any(scale < 1e-10) or np.any(np.linalg.norm(y,axis=1) < 1e-10):
        raise ValueError("missing key or response")
    free, gram = _project(x,scale,guards/np.linalg.norm(guards,axis=1,keepdims=True))
    return _assemble(x,guards,names,gain_limit,(y/scale).T,free,gram,ceiling)


def diagnostics(bank, rows, target=None):
    """Measure full effect, reference drift and all single-group removals."""
    active = dict.fromkeys(bank.names,1.)
    check_splits(rows)
    if set(r.group for r in rows) != set(active):
        raise ValueError("group mismatch")
    target = contrasts(rows) if target is None else np.asarray(target)
    if target.shape != (len(rows),rows[0].residuals.shape[-1]) or not np.isfinite(target).all():
        raise ValueError("invalid diagnostic target")
    x, ref = np.stack([r.keys for r in rows]).astype(float).transpose(1,0,2)
    edit = bank.candidate(active)
    pred = edit.shift(x)
    neutral = edit.shift(ref)
    scores = dict(error=0.,neutral=0.,muted=0.,retained=0.)
    for name in active:
        mask = np.array([r.group == name for r in rows])
        only = bank.candidate({k:float(k==name) for k in active})
        off = bank.candidate({**active,name:0.})
        norm = np.linalg.norm(target[mask])
        if norm < 1e-10:
            raise ValueError("no held effect")
        for key, vals in (("error",pred-target),("neutral",neutral),
                          ("muted",off.shift(x) if off else np.zeros_like(x[:,:1])),
                          ("retained",only.shift(x)-target)):
            ratio = float(np.linalg.norm(vals[mask])/norm)
            if not np.isfinite(ratio):
                raise ValueError("nonfinite diagnostic")
            scores[key] = max(scores[key],ratio)
    return scores


def screen(fit, validation, challenge, *, gain_limit, max_error, max_spill):
    """No automatic apply. The final audit partition must stay outside this call."""
    check_splits(fit,validation,challenge)
    if not (0 <= max_error < 1 and 0 <= max_spill < 1):
        raise ValueError("explicit screening limits required")
    bank = estimate(fit,gain_limit=gain_limit)
    for rows in (fit,validation,challenge):
        scores = diagnostics(bank,rows)
        if (max(scores["error"],scores["retained"]) > max_error or
                max(scores["muted"],scores["neutral"]) > max_spill):
            raise ValueError(f"insufficient selectivity {scores}")
    return bank
