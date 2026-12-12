"""Read-only fixed-prefix transport. No preference inference or deployment API."""
from dataclasses import dataclass
import numpy as np

from .fit import Edit


def direct_score(original, source, candidate, *, floor):
    """Changes in centered logits. Report every row, including no-signal rows."""
    a,b,c = (np.asarray(m,dtype=float) for m in (original,source,candidate))
    if (not np.isfinite(floor) or floor < 0 or a.ndim != 2 or not a.size or
            a.shape != b.shape or a.shape != c.shape or
            not all(np.isfinite(m).all() for m in (a,b,c))):
        raise ValueError("finite equal batches and a nonnegative noise floor required")
    goal, move = b-a, c-a
    for m in (goal,move):
        m -= m.mean(axis=1,keepdims=True)
    def size(m):
        return np.linalg.norm(m,axis=1)
    signal, drift, err = size(goal),size(move),size(goal-move)
    active = signal > floor
    ratios = [float(e/s) if keep else None for e,s,keep in zip(err,signal,active)]
    return dict(relative=float(np.linalg.norm(err[active])/np.linalg.norm(signal[active]))
                if active.any() else None, rows=ratios,
                signal_rms=float(np.sqrt(np.mean(signal**2))),
                drift_rms=float(np.sqrt(np.mean(drift**2))),
                bad=int(np.sum(active & (err>=signal))),
                reversed=int(np.sum(active & (drift>floor) & ((goal*move).sum(1)<0))),
                silent=int(np.sum(~active)), false_moves=int(np.sum(~active & (drift>floor))))


def solve(keys, delta, guard):
    """Direct paired ridge with a protected span. Never uses a sham as a target."""
    x,y,g = (np.asarray(m,dtype=float) for m in (keys,delta,guard))
    if (not all(m.ndim==2 and m.size and np.isfinite(m).all() for m in (x,y,g))
            or len(x)>16 or len(x)!=len(y) or len(g)>32 or g.shape[1]!=x.shape[1]):
        raise ValueError("invalid bank")
    if np.linalg.norm(y) <= 1e-10:
        raise ValueError("no direct effect")
    _,s,v = np.linalg.svd(g,full_matrices=False)
    v = v[s > s[0]*1e-7]
    free = x - (x @ v.T) @ v
    scale = np.mean(np.sum(x*x,axis=1))
    if scale < 1e-15 or np.linalg.norm(free) < 1e-8*np.linalg.norm(x):
        raise ValueError("no usable key")
    right = np.linalg.solve(free @ free.T + .001*scale*np.eye(len(x)),free)
    return Edit(y.T.astype('float32'),right.astype('float32'))


@dataclass(frozen=True)
class Capture:
    owner: object
    attn: np.ndarray
    mid: np.ndarray
    down: np.ndarray
    final: np.ndarray
    evaluated: int


def capture(heart, ids, positions):
    """Tap only the selected rows. The prefix cache belongs to this offline run."""
    import torch
    if (heart._original is not None or not positions or len(positions)>16 or
            sorted(set(positions))!=list(positions) or positions[0]<0 or
            positions[-1]>=len(ids) or len(ids)>heart.max_input_tokens):
        raise ValueError("clean base and ordered positions required")
    layer = heart.model.model.layers[-1]
    start = heart._align(ids[:positions[0]+1])
    indices = torch.tensor(positions)-start
    values = {}
    def tap(name):
        def save(module,args):
            values[name] = args[0][0].index_select(0,indices).detach().float().numpy().copy()
        return save
    modules = dict(attn=layer.self_attn.o_proj,mid=layer.post_attention_layernorm,
                   down=heart.proj,final=heart.model.model.norm)
    handles = []
    try:
        for name,module in modules.items():
            handles.append(module.register_forward_pre_hook(tap(name)))
        heart._forward(ids[start:])
    finally:
        for handle in handles:
            handle.remove()
    return Capture(heart._epoch, evaluated=len(ids)-start, **values)


def preview(heart, sample, site="down", edit=None, constant=None):
    """For o_proj replay the final tokenwise MLP. Cached attention stays untouched."""
    import torch
    if (heart._original is not None or sample.owner is not heart._epoch or
            site not in ("attn","down") or (edit is not None and constant is not None)):
        raise ValueError("invalid preview on this base")
    with torch.inference_mode():
        layer = heart.model.model.layers[-1]
        hidden = torch.from_numpy(sample.mid if site=="attn" else sample.final)
        if edit is not None:
            hidden = hidden + torch.from_numpy(edit.shift(getattr(sample,site)))
        if constant is not None:
            hidden = hidden + torch.as_tensor(constant,dtype=hidden.dtype)
        if site=="attn":
            hidden = hidden + layer.mlp(layer.post_attention_layernorm(hidden))
        return heart.model.lm_head(heart.model.model.norm(hidden)).float().numpy()


def compare(heart, pairs, guard, control, *, floor=1e-6):
    """Use exactly two fit turns, two future turns and two disjoint control calls."""
    if len(pairs)!=4 or any(s.owner is not heart._epoch for pair in pairs for s in pair):
        raise ValueError("four aligned pairs on one base required")
    if guard.owner is not heart._epoch or guard is control:
        raise ValueError("independent controls required")
    def batch(i,field):
        return np.concatenate([getattr(p[i],field) for p in pairs[:2]])
    constant = (batch(1,"final")-batch(0,"final")).mean(axis=0)
    methods = {"mean":dict(constant=constant)}
    for site,field in (("attn","mid"),("down","final")):
        methods[site] = dict(site=site,edit=solve(batch(0,site),batch(1,field)-batch(0,field),
                                                  getattr(guard,site)))
    report = {}
    for name,params in methods.items():
        def assess(a,b):
            return direct_score(preview(heart,a),preview(heart,b),preview(heart,a,**params),floor=floor)
        report[name] = dict(turns=[assess(*p) for p in pairs],
                            guard=assess(guard,guard),control=assess(control,control))
    for name in ("attn","down"):
        info = report[name]
        info["promising"] = bool(all(
            row["relative"] is not None and row["relative"] < min(1.,baseline["relative"]) and
            row["reversed"]==0 and row["false_moves"]==0
            for row,baseline in zip(info["turns"][2:],report["mean"]["turns"][2:]))
            and info["control"]["drift_rms"] < report["mean"]["control"]["drift_rms"])
    return report,methods


def span_floor(change, directions, extra=None):
    """Minimum relative error allowing answer-dependent mixtures for each row.

    Uses a thin basis, with a separate optional direction for each row.
    The oracle may only be used after fit. It has no deployable coefficients.
    """
    y,d = (np.asarray(t,dtype=float) for t in (change,directions))
    if (y.ndim!=2 or d.ndim!=2 or y.shape[1]!=d.shape[1] or not y.size or not d.size
            or not np.isfinite(y).all() or not np.isfinite(d).all()):
        raise ValueError("invalid oracle inputs")
    if extra is not None and (extra.shape!=y.shape or not np.isfinite(extra).all()):
        raise ValueError("row mismatch")
    total = np.linalg.norm(y)
    if total < 1e-10:
        return None
    # Thin SVD handles dependent/duplicated directions without a hidden-size inverse.
    _,values,v = np.linalg.svd(d,full_matrices=False)
    basis = v[values>values[0]*1e-12]
    def residual(m):
        return m - (m @ basis.T) @ basis
    leftover = residual(y)
    if extra is not None:
        u = residual(np.asarray(extra,dtype=float))
        mag = np.linalg.norm(u,axis=1,keepdims=True)
        u = np.divide(u,mag,out=np.zeros_like(u),where=mag>1e-12)
        leftover -= (leftover*u).sum(axis=1,keepdims=True)*u
    return float(np.linalg.norm(leftover)/total)


def localization(heart, pairs, methods):
    """Frozen floating-point model only. No new forward of the transformer."""
    import torch
    head = heart.model.lm_head
    if not isinstance(head,torch.nn.Linear) or head.bias is not None:
        raise ValueError("requires floating-point linear head without bias")
    def center(m):
        m = m.astype(float)
        return m-m.mean(axis=1,keepdims=True)
    down = methods["down"]["edit"].left.T
    attn = methods["attn"]["edit"].left.T
    with torch.inference_mode():
        # RMSNorm rescales each direction by a nonzero scalar, preserving its span.
        projected = center(head(heart.model.model.norm(torch.from_numpy(down))).float().numpy())
    out = []
    for a,b in pairs[2:]:
        clean = center(preview(heart,a))
        goal = center(preview(heart,b))-clean
        actual = center(preview(heart,a,**methods["down"]))-clean
        out.append(dict(down_logit=span_floor(goal,projected,clean),
                        down_check=span_floor(actual,projected,clean),
                        attn_mid=span_floor(b.mid-a.mid,attn)))
    return out
