"""Replayable optional prior-context tendency, not a reward or truth estimator.

The owning Chain stores actual evidence and owns the invocation clock. This
module has no scheduler, independent store, model calls or policy optimizer.
"""
from math import isfinite, log

VERSION = "exponential-context-v1"
ACTIVE_UNIT_SECONDS = 10.0  # initial comparison scale, not calibrated
TARGET_KINDS = frozenset(("note", "handoff", "memory"))
MAX_OPTIONAL = 2
OPTIONAL_CHARS = 700


def valid_rate(value):
    return type(value) in (int, float) and isfinite(value) and .25 <= value <= 4.


def segment(h, q, rate=1.):
    if type(h) not in (int,float) or type(q) not in (int,float) or not (
        isfinite(h) and isfinite(q) and -1 <= h <= 1 and -1 <= q <= 1
    ):
        raise ValueError("invalid tendency input")
    if not valid_rate(rate):
        raise ValueError("invalid temperament rate")
    # Preserve q and target amplitude; temperament changes only time scale.
    # Rate is frozen at assessment admission, never recomputed on replay.
    return (float(h), max(-1., min(1., h + .8*q)), 4./((1.+abs(q))*rate))


def evaluate(seg, u):
    h,b,T = seg
    if not isfinite(u) or u < 0:
        raise ValueError("invalid tendency clock")
    H = b + (h-b)*2.**(-u/T)
    return (H, -log(2.)/T*(H-b))


def event_allowed(state, event, mode):
    """Legacy trust and experimental model scoring are distinct authorities."""
    model = event.get("admission") == "model-scored-v1"
    reviewed = (event.get("review") or {}).get("verdict") == "eligible"
    if model:
        if mode != "model-scored" or reviewed:
            return False
        from .experience import current
        attempt = state["objects"].get(event.get("attempt_id"), {})
        return (attempt.get("kind") == "appraisal_attempt"
                and attempt.get("status") == "admitted"
                and bool(event.get("appraisal_sources"))
                and all(current(state, loc) for loc in event["appraisal_sources"]))
    if event.get("admission")=="trusted-oracle-control-v1":
        from .experience import current
        return mode=="trusted" and bool(event.get("appraisal_sources")) and all(
            current(state,loc) for loc in event["appraisal_sources"])
    return mode == "trusted" or reviewed


def projection(state, *, new=False, clock_mode="calls", assessment_mode="trusted"):
    """One pair for the latest assessed context, no carry to a new chain.

    Neutral assessments are retained but do not cancel an existing segment.
    Replay uses original committed clock coordinates, not count of retained
    records or elapsed wall time. Target versions and sources must still exist.
    """
    coordinate = "active_clock" if clock_mode=="active" else "clock"
    now = (state.get("dynamics_active_seconds",0.)/ACTIVE_UNIT_SECONDS if clock_mode=="active"
           else state.get("dynamics_clock",0))
    zero = {"H":0., "V":0., "m":0., "target":None, "outcome":None,
            "sources":[], "clock":now, "policy":VERSION}
    if clock_mode=="active":
        zero["clock_mode"]="active"
    if new:
        return zero
    objects = state["objects"]
    events = [(k,o) for k,o in objects.items()
              if o["kind"]=="context_assessment" and o["chain"]==state["chain"]
              and o["policy"]==VERSION and o["q"]!=0
              and o.get("clock_mode","calls")==clock_mode
              and event_allowed(state,o,assessment_mode)
              and o["target"] in objects and o["outcome"] in objects
              and objects[o["target"]]["version"]==o["target_version"]]
    if not events:
        return zero
    events.sort(key=lambda item: (item[1][coordinate],int(item[0])))
    target = events[-1][1]["target"]
    events = [(k,o) for k,o in events if o["target"]==target]
    seg, at = (0.,0.,4.), 0
    used = []
    for key,event in events:
        h,_ = evaluate(seg,event[coordinate]-at)
        candidate = segment(h,event["q"],event.get("rate_multiplier",1.))
        # Saturation or the same target must not reset an active segment.
        if candidate[1] != seg[1]:
            seg,at = candidate,event[coordinate]
        used.append(key)
    H,V = evaluate(seg,zero["clock"]-at)
    return zero | {"H":H,"V":V,"target":target,
                   "outcome":events[-1][1]["outcome"],"sources":used}


def rank_context(state, relevance, *, new=False, mode="off", feedback=False,
                 clock_mode="calls", assessment_mode="trusted"):
    """Rank only optional historical excerpts. Mandatory context is external.

    Same candidate pool and caps in neutral/conditioned modes. H changes the
    old anchor's rank; negative V separately favors its actual outcome. No
    claim that lexical overlap measures semantic utility or that a rank change
    equals learned cognition. No feedback-derived numerical update.
    """
    if mode=="off" and not feedback:
        return []
    p = projection(state,new=new,clock_mode=clock_mode,assessment_mode=assessment_mode)
    objects = state["objects"]
    anchor = p["target"]
    related = anchor is not None and relevance(objects[anchor]) > 0
    H = p["H"] if related and mode in ("conditioned","h-only") else 0.
    V = p["V"] if related and mode in ("conditioned","v-only") else 0.
    choices = []
    for key,obj in objects.items():
        if key==state["frontier_id"]:
            continue
        is_own = obj["kind"] in TARGET_KINDS and obj["origin"]=="aram"
        is_outcome = related and key==p["outcome"]
        is_feedback = (feedback and obj["kind"]=="context_feedback"
                       and obj["target"] in objects
                       and objects[obj["target"]]["version"]==obj["target_version"]
                       and relevance(objects[obj["target"]])>0)
        if not (is_own or is_outcome or is_feedback):
            continue
        if mode=="off" and not is_feedback:
            continue
        base = relevance(objects[anchor]) if is_outcome else (
            relevance(objects[obj["target"]]) if is_feedback else relevance(obj))
        if base<=0:
            continue
        delta = .25*H if related and key==anchor else 0.
        if is_outcome:
            delta += min(.25, max(0.,-V)*.5)
        choices.append((base+delta,int(key),key,is_feedback))
    choices.sort(reverse=True)
    # An enabled feedback condition reserves at most one existing slot. It
    # cannot silently lose both slots to ordinary history in a matched probe.
    # No additional budget and no numerical reward ranking.
    first = next((key for _,_,key,f in choices if f),None)
    return ([first] if first is not None else [])+[key for _,_,key,f in choices
                  if key!=first and not f]
