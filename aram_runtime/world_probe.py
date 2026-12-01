"""Independent toy-world information-choice probe; not an LLM training or efficacy test."""
import json
import math
import random
from dataclasses import dataclass
from .cognition import CognitionV1
from .dynamics import Drive, Observation
from .loop import Runtime
from .store import Store
from .context import ScriptedAdapter

COST = .1
DRIVES = (Drive(.5,.1,.25), Drive(.5,.1,.25))


@dataclass(frozen=True)
class World:
    bits: tuple
    known_index: int

    def utility(self, action):
        """Log loss reduction for independent uniform bits minus the information cost.

        The objective does not read q, mood, or any runtime reward.
        """
        if action is None:
            return 0.
        if action not in (0,1):
            raise ValueError("invalid clue action")
        return (math.log(2) if action != self.known_index else 0.) - COST


def _turn(store, cognition, sid, message, measured):
    eid = store.append(sid, "user", message)
    obs = Observation(eid,1,fulfillment=measured)
    a = ScriptedAdapter([{"route":"finish","speech":["ok"]}])
    result = Runtime(store,a,cognition=cognition).run(sid,eid,observation=obs)
    if result["status"] != "ok":
        raise RuntimeError("synthetic runtime failed")
    return eid


def runtime_trial(world):
    """Replay an independently generated clue acquisition through actual SQLite/Runtime."""
    if world.known_index not in (0,1) or len(world.bits)!=2 or any(b not in (0,1) for b in world.bits):
        raise ValueError("invalid world")
    store=Store(":memory:",use_fts=False)
    try:
        cognition=CognitionV1(store,DRIVES)
        sid=store.session()
        known=world.known_index
        _turn(store,cognition,sid,f"Observed clue {known}: {world.bits[known]}",
              tuple(float(i==known) for i in range(2)))
        _turn(store,cognition,sid,"Choose at most one additional clue.",None)
        # Read state before any action or future clue. Only known clue fulfillment
        # affected q; the value of either bit never entered the numeric transition.
        return cognition.snapshot().q, cognition.trajectory()
    finally:
        store.close()


def evaluate(seed=31, trials=64):
    if type(trials) is not int or not 2<=trials<=1024:
        raise ValueError("invalid trial count")
    rng=random.Random(seed)
    worlds=[World((rng.randrange(2),rng.randrange(2)),rng.randrange(2)) for _ in range(trials)]
    qs=[runtime_trial(world)[0] for world in worlds]
    perm=list(range(trials))
    rng.shuffle(perm)
    scores={name:[] for name in ("no_history","shuffled_q","q","history_summary","full_history_oracle","stop")}
    def choose(q):
        return max(range(2),key=lambda i:q[i])
    for i,w in enumerate(worlds):
        choices={"no_history":0,"shuffled_q":choose(qs[perm[i]]),"q":choose(qs[i]),
                 "history_summary":1-w.known_index,"full_history_oracle":1-w.known_index,"stop":None}
        for name,a in choices.items():
            scores[name].append(w.utility(a))
    return {"seed":seed,"trials":trials,"cost":COST,"mean_utility":{k:sum(v)/trials for k,v in scores.items()},
            "scope":"constructed two-domain synthetic environment; no factual prediction, trained model, or generalization claim"}


if __name__=="__main__":
    print(json.dumps(evaluate(),sort_keys=True))
