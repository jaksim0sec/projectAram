"""Read-only GQA value and output projection diagnostics. No parameter writes."""
import numpy as np


def reads(weights, hidden):
    """One read vector per query head, for a single query position."""
    a, x = (np.asarray(t, dtype=np.float64) for t in (weights, hidden))
    if (a.ndim != 2 or x.ndim != 2 or a.shape[1] != len(x) or not a.size or not x.size
            or not np.isfinite(x).all() or not np.isfinite(a).all()
            or np.min(a) < 0 or not np.allclose(a.sum(1), 1, atol=1e-5)):
        raise ValueError("invalid attention observation")
    return a @ x


def bound(inputs, desired, guards, probe, *, tol=1e-6):
    """Exact achievable floor and minimum Frobenius cost after guard projection.

    Rows correspond to query heads sharing one V block, or queries for O.
    Only scalar diagnostics leave this function. No edited layer is assembled.
    """
    x, y, g, z = [np.asarray(t, dtype=np.float64) for t in (inputs, desired, guards, probe)]
    if (not all(t.ndim == 2 and t.size and np.isfinite(t).all() for t in (x, y, g, z))
            or len(x) != len(y) or x.shape[1] != g.shape[1] or z.shape[1] != x.shape[1]
            or not 0 < tol < 1 or not np.linalg.norm(y) or not np.linalg.norm(x)):
        raise ValueError("invalid geometry")
    _, s, v = np.linalg.svd(g, full_matrices=False)
    basis = v[s > s[0]*tol]
    free = x - (x @ basis.T) @ basis
    u, s, v = np.linalg.svd(free, full_matrices=False)
    keep = s > np.linalg.norm(x)*tol
    u, s, v = u[:, keep], s[keep], v[keep]
    coefficients = (u.T @ y) / s[:, None]
    target = np.linalg.norm(y)
    return dict(rank=len(s), floor=float(np.linalg.norm(y-u@(u.T@y))/target),
                cost=float(np.linalg.norm(coefficients)),
                guard=float(np.linalg.norm((g@v.T)@coefficients)/target),
                spill=float(np.linalg.norm((z@v.T)@coefficients)/target))


def quantized_loss(weight, change):
    """Rowwise W8 thought experiment, no edits to a model."""
    def quantize(w):
        scale = np.maximum(np.abs(w).max(1, keepdims=True), 1e-12)/127
        return np.rint(w/scale).clip(-127, 127)*scale
    w, d = [np.asarray(t, dtype=np.float32) for t in (weight, change)]
    if w.shape != d.shape or w.ndim != 2 or not np.linalg.norm(d):
        raise ValueError("expected nonzero matrix change")
    observed = quantize(w+d)-quantize(w)
    return float(np.linalg.norm(observed-d)/np.linalg.norm(d))
