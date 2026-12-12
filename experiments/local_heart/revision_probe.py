"""Deterministic synthetic comparisons. Gain is in residual/key units."""
from statistics import median
from time import perf_counter_ns

import numpy as np

from .fit import fit
from .revision import prepare


def geometry(rho, sign):
    a, other, guard = np.eye(3)
    x = np.stack([a, rho*a + np.sqrt(1-rho*rho)*other])
    base = np.array([[1.,0.]]*2)
    target = np.array([[1.,.1],[1.,sign*.1]])
    return x, base, target, guard[None,:]


def compare(rho, sign, budget):
    x, base, target, guards = geometry(rho, sign)
    single = [fit(x[[i]],base[[i]],target[[i]],guards) for i in range(2)]
    summed = sum(e.left @ e.right for e in single)
    ridge = fit(x,base,target,guards)
    bank = prepare(x,base,target,guards,["A","B"],gain_limit=budget)
    return (np.linalg.norm(summed,2), np.linalg.norm(ridge.left @ ridge.right,2),
            np.linalg.norm(single[0].shift(x[1])), bank.full_gain, bank.worst_gain,
            bank.admissible)


def neighborhood(cosine):
    """A constructed neighbor of muted B tilted toward A. Unit keys only."""
    if not 0 <= cosine <= 1:
        raise ValueError("positive cosine required")
    args = geometry(.8,1)
    a, b = args[0]
    bank = prepare(*args,["A","B"],gain_limit=.1)
    edit = bank.candidate({"A":1,"B":0})
    tangent = a - b * (a @ b)
    sine = np.sqrt(1-cosine**2)
    neighbor = cosine*b + sine*tangent/np.linalg.norm(tangent)
    anchor = np.linalg.norm(edit.shift(a))
    muted = np.linalg.norm(edit.shift(b))
    # Triangle inequality for every unit key at least this close to B.
    bound = muted + sine*(bank.worst_gain + bank.rounding_margin)
    return muted/anchor, np.linalg.norm(edit.shift(neighbor))/anchor, bound/anchor


def bench():
    rng = np.random.default_rng(4700)
    x = rng.normal(size=(16,8192))
    before = rng.normal(size=(16,2560))
    after = before + .08*rng.normal(size=before.shape)
    guards = rng.normal(size=(16,8192))
    names = [str(i//2) for i in range(16)]
    levels = {k:i/7 for i,k in enumerate(dict.fromkeys(names))}
    def build():
        return prepare(x,before,after,guards,names,gain_limit=.1)
    bank = build()
    def revise():
        return bank.candidate(levels)
    def us(fn, repeats):
        fn()
        times = []
        for _ in range(repeats):
            start = perf_counter_ns()
            fn()
            times.append(perf_counter_ns()-start)
        return round(median(times)/1000, 1)
    edit = revise()
    print("median us: prepare(21)", us(build,21), "candidate(201)", us(revise,201),
          "factor bytes", edit.left.nbytes + edit.right.nbytes)


if __name__ == "__main__":
    print("rho sign sum_gain ridge_gain drop_B_leak full_gain worst_gain eligible(.1)")
    for rho in (0,.5,.8,.9,.95,.98):
        for sign in (1,-1):
            *values, ok = compare(rho,sign,.1)
            print(rho, sign, *(f"{v:.6f}" for v in values), ok)
    print("cos_to_B muted_B/A neighbor/A upper/A")
    for similarity in (.995,.98,.95):
        print(similarity, *(f"{v:.8f}" for v in neighborhood(similarity)))
    bench()
