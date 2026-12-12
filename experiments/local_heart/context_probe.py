"""Synthetic identification checks. The planted oracle never enters estimation."""
from statistics import median
from time import perf_counter_ns

import numpy as np

from .context import Observation, check_splits, diagnostics, estimate, screen

LIMITS = dict(gain_limit=.15,max_error=.4,max_spill=.23)


def panels(seed, case="ordinary", width=96, hidden=32):
    rng = np.random.default_rng(seed)
    owner = object()
    # Paired keys contain a common cue, surface, context and unrelated variation.
    # Coordinates are rotated, so the estimator has no access to planted axes.
    def frame(d,k):
        return np.linalg.qr(rng.normal(size=(d,k)))[0].T
    inputs, outputs = frame(width,64), frame(hidden,12)
    result = []
    for split,n in enumerate((8,8,8,12)):
        rows, oracle = [], []
        for group in (0,1):
            for i in range(n):
                s = (-1 if i%2 else 1) * rng.uniform(.7,1.1)
                # Equal cue counts. Different contexts, including one-sided effects.
                ref = inputs[0] + .25*rng.normal(size=5) @ inputs[1:6]
                feature = inputs[6+group]
                if group:
                    feature = .35*inputs[6] + np.sqrt(1-.35**2)*feature
                if case == "alias":
                    feature = inputs[6]
                if case == "shortcut":
                    feature = inputs[8+group]*(1 if split==0 else -1)
                key = ref + s*feature + .75*rng.normal(size=54) @ inputs[10:]/np.sqrt(54)
                base = outputs[0]
                effect = .04*s*outputs[1+group]
                if case == "null":
                    effect = effect*0
                if case == "one-sided" and s < 0:
                    effect = effect*0
                    key -= s*feature
                truth = effect.copy()
                if case in ("confounded","persistent"):
                    # Same observations as ordinary, but a cue x context artifact
                    # accounts for the *entire* apparent effect. No identifying signal.
                    truth *= 0
                    if case == "confounded" and split >= 2:
                        # An independent intervention breaks the surface shortcut.
                        effect *= 0
                shared = .045*outputs[3]+.007*rng.normal(size=3) @ outputs[4:7]
                sham = .02*outputs[7]
                noise = .001*rng.normal(size=(2,4)) @ outputs[8:]
                r = np.array([[base,base+sham+shared+effect+noise[0],base+sham],
                              [base,base+sham+shared+noise[1],base+sham]])
                rows.append(Observation(str(group),f"{split}-{group}-{i}",
                                        f"{split}-{i}",owner,np.stack([key,ref]),r))
                oracle.append(truth)
        result.append((rows,np.stack(oracle)))
    check_splits(*(rows for rows,_ in result))
    return result


def experiment(seeds=32):
    print("ordinary, median worst-group ratios on independent audit. No threshold selection.")
    for name,n,pooled,matched in (("raw_single",1,False,False),("raw_multi",8,False,False),
                                  ("matched_single",1,False,True),("matched_multi",8,False,True),
                                  ("matched_pool",8,True,True)):
        records = []
        for seed in range(seeds):
            (rows,_),(valid,_),(challenge,_),(audit,oracle) = panels(seed)
            fit = rows[:n]+rows[8:8+n]
            try:
                bank = estimate(fit,gain_limit=LIMITS["gain_limit"],pooled=pooled,matched=matched)
                val = diagnostics(bank,valid)
                ok = max(val["error"],val["retained"]) <= LIMITS["max_error"] and (
                    max(val["muted"],val["neutral"]) <= LIMITS["max_spill"])
                records.append(dict(validation_pass=float(ok),**diagnostics(bank,audit,oracle)))
            except ValueError as exc:
                if "unsafe subset" not in str(exc):
                    raise
        print(name, "gain_rejections",seeds-len(records),
              "validation_pass",sum(int(r["validation_pass"]) for r in records),
              {k:round(median(r[k] for r in records),4)
               for k in ("error","neutral","muted","retained")} if records else {})
    for case in ("ordinary","null","alias","shortcut","one-sided","confounded","persistent"):
        passed = initial = 0
        for seed in range(seeds):
            (rows,_),(val,_),(challenge,_),_ = panels(seed,case)
            try:
                bank = estimate(rows,gain_limit=LIMITS["gain_limit"])
                scores = [diagnostics(bank,part) for part in (rows,val)]
                initial += int(all(max(s["error"],s["retained"]) <= LIMITS["max_error"]
                                   and max(s["muted"],s["neutral"]) <= LIMITS["max_spill"]
                                   for s in scores))
                screen(rows,val,challenge,**LIMITS)
                passed += 1
            except ValueError:
                pass
        print("screen",case,initial,"->",passed,"of",seeds)


def bench():
    (rows,_),(val,_),(challenge,_),_ = panels(4700,width=8192,hidden=2560)
    times = []
    for _ in range(12):
        start = perf_counter_ns()
        bank = screen(rows,val,challenge,**LIMITS)
        times.append((perf_counter_ns()-start)/1e6)
    edit = bank.candidate(dict.fromkeys(bank.names,1.))
    print("screen ms",round(median(times[1:]),2),"factor bytes",edit.left.nbytes+edit.right.nbytes)


if __name__ == "__main__":
    experiment()
    bench()
