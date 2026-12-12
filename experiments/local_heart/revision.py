"""Offline selective attenuation on a fixed bank. No model writes or evidence inference."""
from dataclasses import dataclass
from itertools import product

import numpy as np

from .fit import Edit, _prepare


@dataclass(frozen=True)
class Bank:
    _left: np.ndarray
    _right: np.ndarray
    _index: np.ndarray
    names: tuple
    full_gain: float
    worst_gain: float
    worst_on: tuple
    limit: float
    rounding_margin: float

    @property
    def admissible(self):
        return self.worst_gain + self.rounding_margin <= self.limit

    def candidate(self, levels):
        """Absolute levels, never increments. None means return to the clean base."""
        if set(levels) != set(self.names):
            raise ValueError("provide each group exactly once")
        values = np.asarray([levels[k] for k in self.names], dtype=np.float64)
        if values.shape != (len(self.names),) or not np.all((0 <= values) & (values <= 1)):
            raise ValueError("absolute levels in [0,1] required")
        if not values.any():
            return None
        if not self.admissible:
            raise ValueError(f"unsafe subset {self.worst_on}: {self.worst_gain + self.rounding_margin} > {self.limit}")
        left = (self._left * values[self._index]).astype(np.float32)
        return Edit(left, self._right.copy())


def prepare(x, before, with_experience, protect, groups, *, gain_limit,
            strength=.5, max_fraction=.12):
    """One label per key, up to eight independently revisable groups across 16 keys.

    Inputs come from the same clean base. A gain budget is an experiment parameter
    in residual/key units. The original fit's gain limit still applies.
    """
    left, free, gram, ceiling = _prepare(x, before, with_experience, protect,
                                         strength, max_fraction)
    return _assemble(x, protect, groups, gain_limit, left, free, gram, ceiling)


def _assemble(x, protect, groups, gain_limit, left, free, gram, ceiling):
    groups = tuple(groups)
    if len(groups) != len(free) or not all(isinstance(g,str) and g.strip() for g in groups):
        raise ValueError("one named group per key")
    names = tuple(dict.fromkeys(groups))
    if len(names) > 8 or not np.isfinite(gain_limit) or gain_limit <= 0:
        raise ValueError("group count or gain budget")
    index = np.array([names.index(g) for g in groups])
    # Dual keys. At a muted key the other columns must still produce zero.
    right = np.linalg.solve(gram, free).astype(np.float32)
    left = left.astype(np.float32)
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        raise ValueError("unrepresentable factors")
    # Check the stored dual against the original keys and guards after rounding.
    def unit(m):
        m = np.asarray(m, dtype=np.float64)
        return m / np.linalg.norm(m, axis=1, keepdims=True)
    if (not np.allclose(unit(x) @ right.T, np.eye(len(free)), atol=1e-5, rtol=0)
            or np.max(np.abs(unit(protect) @ right.T)) > 1e-5):
        raise ValueError("unstable dual")
    # All intermediate levels are convex combinations of on/off corners.
    # Orthogonal factors preserve singular values. Only small cores are enumerated.
    l = np.linalg.qr(left.astype(np.float64), mode="r")
    r = np.linalg.qr(right.T.astype(np.float64), mode="r")
    corners = np.array(list(product((0.,1.), repeat=len(names))))
    gains = np.linalg.norm((l * corners[:,None,index]) @ r.T, ord=2, axis=(1,2))
    worst = int(gains.argmax())
    if not np.isfinite(gains).all():
        raise ValueError("nonfinite gain")
    # One final float32 rounding of the scaled left factor. Excludes model merge.
    margin = np.finfo(np.float32).eps * np.linalg.norm(l) * np.linalg.norm(r)
    margin += np.sqrt(left.size) * float(np.finfo(np.float32).tiny) * np.linalg.norm(r)
    for array in left, right, index:
        array.setflags(write=False)
    return Bank(left, right, index, names, float(gains[-1]), float(gains[worst]),
                tuple(k for k,on in zip(names,corners[worst]) if on),
                float(min(gain_limit, ceiling)), float(margin))
