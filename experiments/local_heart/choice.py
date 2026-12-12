"""Independent, read-only diagnostic for *binary, single-token* choices."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Contrast:
    choice: float
    symbol: float
    position: float
    interaction: float

    @property
    def consistent(self):
        """Does the shift follow the same option across all four assignments?"""
        return (abs(self.choice) > 0 and
                all(self.choice * (self.choice + label*self.symbol + order*self.position
                                    + label*order*self.interaction) > 0
                    for label in (1,-1) for order in (1,-1)))


def decompose(margins):
    """Input is change in log odds of symbol 0 vs 1, always in fixed symbol order.

    Rows: option A first, then A second. Columns: A assigned symbol 0, then 1.
    The four orthogonal contrasts separate fixed-symbol and first-position shifts.
    """
    m = np.asarray(margins,dtype=float)
    if m.shape != (2,2) or not np.isfinite(m).all():
        raise ValueError("four finite changes in symbol log odds required")
    label = np.array([[1.,-1.]])
    order = label.T
    return Contrast(*(float((m*axis).mean()) for axis in (label,1.,order*label,order)))


def audit(heart, edit, grid, symbols):
    """Each cell supplies (clean, state, sham) observations on a fresh task.

    Caller verifies actual option identity, order, equivalent instructions, token
    boundaries, source independence and a meaningful sham. Never applies the edit.
    """
    if len(grid) != 2 or any(len(row) != 2 for row in grid):
        raise ValueError("expected crossed order and symbol assignments")
    cells = [cell for row in grid for cell in row]
    if any(len(cell) != 3 for cell in cells):
        raise ValueError("clean, state and sham required")
    samples = [s for cell in cells for s in cell]
    if len(set(map(id,samples))) != 12 or any(s.owner is not heart._epoch for s in samples):
        raise ValueError("duplicate or stale observations")
    i,j = symbols
    if not (i != j and min(i,j) >= 0 and max(i,j) < samples[0].logits.numel()):
        raise ValueError("two different in-vocabulary symbols required")
    def odds(v):
        return float(v[i])-float(v[j])
    predicted = heart.preview(edit,[cell[0] for cell in cells])
    reference = [odds(s.logits)-odds(p.logits) for _,s,p in cells]
    candidate = [odds(logits)-odds(cell[0].logits) for logits,cell in zip(predicted,cells)]
    return tuple(decompose(np.reshape(m,(2,2))) for m in (reference,candidate))
