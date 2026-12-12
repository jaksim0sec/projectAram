"""Finite design audit and conditional memory algebra. No text or model access."""
from itertools import permutations
import json

import numpy as np


def panel(n, shift=0):
    """Roles and fillers in physical order. Edge i -> (i + shift) mod n."""
    if n not in (2, 3):
        raise ValueError("only paired and triangular designs")
    rows = list(permutations(range(n)))
    r, f, length = zip(*((a, b, k) for k in (0, 1) for a in rows for b in rows))
    r, f = np.asarray(r), np.asarray(f)
    edges = np.roll(f, -shift, axis=1)
    bound = np.take_along_axis(edges, r.argsort(axis=1), axis=1)
    one = np.eye(n)
    # Saturate token x absolute slot within each length stratum.
    slots = np.concatenate([one[r], one[f]], axis=2).reshape(len(r), -1)
    nuisance = (one[:2, :2][list(length), :, None] * slots[:, None]).reshape(len(r), -1)
    basis = np.linalg.qr((one[:, :-1] - one[:, -1:]))[0]
    return nuisance, basis[bound[:, 0]], basis[bound[:, 1]]


def audit(n):
    x, s, o = panel(n)
    design = np.column_stack((s, o))
    _, rotated, _ = panel(n, 1)
    return dict(rows=len(x), rank=int(np.linalg.matrix_rank(design)),
                width=design.shape[1], nuisance_overlap=float(abs(x.T @ design).max()),
                same_slot_hits=int((s == rotated).all(axis=1).sum()))


def separate(y, s, o):
    """Complete balanced three-filler panel only. Return effects and lack of fit."""
    centered = y - y.mean(axis=0)
    u, v = (3 * a.T @ centered / len(y) for a in (s, o))
    own, other = (4*u + 2*v)/3, (2*u + 4*v)/3
    return own, other, centered - s @ own - o @ other


def replace(memory, keys, value, max_gain):
    """Toy dual-key overwrite of row zero. Other keys are protected."""
    if np.linalg.matrix_rank(keys) != len(keys):
        raise ValueError("ambiguous keys")
    dual = np.linalg.pinv(keys)[:, 0]
    if not np.linalg.norm(dual) <= max_gain:
        raise ValueError("unstable write")
    return memory + np.outer(dual, value - keys[0] @ memory)


if __name__ == "__main__":
    print(json.dumps([audit(2), audit(3)], indent=2))
