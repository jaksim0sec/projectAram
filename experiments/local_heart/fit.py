"""Constrained final-MLP edits. Rows of x are down_proj inputs, not token embeddings."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Edit:
    left: np.ndarray    # hidden x rank
    right: np.ndarray   # rank x intermediate

    def shift(self, x):
        return (x @ self.right.T) @ self.left.T


def fit(x, before, with_experience, protect, *, strength=.5, ridge=.001, max_fraction=.12):
    """Minimum-norm multi-key update in the orthogonal complement of protected keys.

    All measurements must come from one frozen base, prior to final RMSNorm.
    No optimizer, autograd, vocabulary-sized matrices or hidden-size inverse.
    Bounds are experiment choices, not calibrated semantic thresholds.
    """
    if not 0 < ridge <= 1:
        raise ValueError("ridge")
    left, free, gram, limit = _prepare(x, before, with_experience, protect, strength, max_fraction)
    right = np.linalg.solve(gram + ridge*np.eye(len(x)),free)
    # Reject amplification from near-collinear keys even when anchor fit looks good.
    gain = np.linalg.norm(np.linalg.qr(left,mode="r") @ np.linalg.qr(right.T,mode="r").T,ord=2)
    if gain > limit:
        raise ValueError("excessive operator gain")
    return Edit(left.astype("float32"), right.astype("float32"))


def _prepare(x, before, with_experience, protect, strength, max_fraction):
    """Shared guard projection and capped directions for ridge and exact experiments."""
    x, a, b, guards = [np.asarray(m, dtype=np.float64)
                       for m in (x, before, with_experience, protect)]
    if not all(m.ndim == 2 and np.isfinite(m).all() for m in (x,a,b,guards)):
        raise ValueError("finite matrices required")
    if not (1 <= len(x) <= 16 and len(a)==len(x) and a.shape==b.shape
            and 1 <= len(guards) <= 32 and guards.shape[1]==x.shape[1]
            and 0 < strength <= 1 and 0 < max_fraction <= .25):
        raise ValueError("shape or edit budget")
    def lengths(m):
        n = np.linalg.norm(m,axis=1,keepdims=True)
        if np.any(n < 1e-10) or not np.isfinite(n).all():
            raise ValueError("degenerate observation")
        return n

    scale = lengths(x)
    free, gram = _project(x, scale, guards / lengths(guards))
    # Radial changes disappear under RMSNorm. Match direction at original scale.
    size = lengths(a)
    change = (b / lengths(b) * size - a) * strength
    norms = lengths(change)
    change *= np.minimum(1.,max_fraction*size/norms)
    return (change/scale).T, free, gram, .5 * np.median(size/scale)


def _project(x, scale, unit_guards):
    unit = x / scale
    # Project away protected *directions*, including duplicate or collinear guards.
    _,s,v = np.linalg.svd(unit_guards,full_matrices=False)
    basis = v[s > s[0]*1e-7]
    free = unit - (unit @ basis.T) @ basis
    gram = free @ free.T
    if np.linalg.eigvalsh(gram)[0] < 1e-5:
        raise ValueError("conflicting or unidentifiable keys")
    return free, gram
