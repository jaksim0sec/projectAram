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


def measure(inputs, desired, guards, probe, *, tol=1e-6):
    """Attainable floor with truncated SVD and minimum cost in the retained space.

    Rows correspond to query heads sharing one V block, or queries for O.
    Return a predicted read difference, never an edited layer.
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
    prediction = (z@v.T)@coefficients
    return prediction, dict(rank=len(s), floor=float(np.linalg.norm(y-u@(u.T@y))/target),
                cost=float(np.linalg.norm(coefficients)),
                guard=float(np.linalg.norm((g@v.T)@coefficients)/target),
                spill=float(np.linalg.norm(prediction)/target))


def bound(*args, **kwargs):
    return measure(*args, **kwargs)[1]


def relative_errors(target, predictions):
    size = np.linalg.norm(target)
    if not np.isfinite(size) or size < 1e-8:
        raise ValueError("no measurable held contrast")
    return {key: float(np.linalg.norm(target-value)/size)
            for key, value in predictions.items()}


def quantized_loss(weight, change, *, from_packed=False):
    """Rowwise W8 thought experiment, no edits to a model."""
    def quantize(w):
        scale = np.maximum(np.abs(w).max(1, keepdims=True), 1e-12)/127
        return np.rint(w/scale).clip(-127, 127)*scale
    w, d = [np.asarray(t, dtype=np.float32) for t in (weight, change)]
    if w.shape != d.shape or w.ndim != 2 or not np.linalg.norm(d):
        raise ValueError("expected nonzero matrix change")
    if from_packed:
        w = quantize(w)
    observed = quantize(w+d)-quantize(w)
    return float(np.linalg.norm(observed-d)/np.linalg.norm(d))


def w8_control():
    """Full shape synthetic matrices. Relative incremental error, not model accuracy."""
    rng = np.random.default_rng(4700)
    for site, rows, cols in (("V", 1024, 2560), ("O", 2560, 4096)):
        w = rng.standard_normal((rows, cols), dtype=np.float32)
        direction = rng.standard_normal((rows, 1), dtype=np.float32) * rng.standard_normal(
            (1, cols), dtype=np.float32)
        direction *= np.linalg.norm(w)/np.linalg.norm(direction)
        for fraction in (.001, .01, .05):
            yield site, fraction, tuple(round(quantized_loss(w, direction*fraction, from_packed=b), 5)
                                        for b in (False, True))


if __name__ == "__main__":
    for site, fraction, error in w8_control():
        print(site, fraction, error)
