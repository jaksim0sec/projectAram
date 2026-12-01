"""Deterministic, operator-driven affect baseline; synthetic observations only."""
from dataclasses import dataclass, replace
from math import exp, isfinite


def bounded(x, lo=-1., hi=1.):
    if type(x) not in (int, float) or not isfinite(x):
        raise ValueError("nonfinite numeric input")
    return max(lo, min(hi, x))


def unit(x):
    if bounded(x, 0., 1.) != x:
        raise ValueError("expected unit interval")
    return float(x)


@dataclass(frozen=True)
class Drive:
    setpoint: float
    drift: float
    relief: float

    def __post_init__(self):
        for x in (self.setpoint, self.drift, self.relief):
            unit(x)


@dataclass(frozen=True)
class Observation:
    id: str
    elapsed: float
    fulfillment: tuple | None = None  # None = idle or unknown; never infer failure
    target: tuple = ()  # (entity, topic, event_kind); synthetic stable IDs
    progress: float | None = None  # measured world outcome, not model emotion
    sources: tuple = ()
    expected_override: float | None = None  # frozen pending prediction, runtime only


@dataclass(frozen=True)
class Recall:
    id: str
    trace: tuple  # event contribution, not the accumulated mood
    sources: tuple = ()


@dataclass(frozen=True)
class Snapshot:
    d: tuple
    q: tuple
    e: tuple = (0., 0.)
    mood: tuple = (0., 0.)
    expected: float | None = None
    outcome: float | None = None
    error: float | None = None
    impulse: tuple | None = None  # unsmoothed event-specific (v,a), absent for idle


class Dynamics:
    """Replayable reference engine. No automatic ticks, tools or LLM writes."""

    def __init__(self, drives):
        self.drives = tuple(drives)
        if not self.drives or not all(isinstance(d, Drive) for d in self.drives):
            raise ValueError("explicit drive configuration required")
        self._events = {}
        self._blocked = set()
        self._reset()

    def _reset(self):
        self._stats = {}  # key -> (count, sum); observed keys only
        self._state = Snapshot(tuple(d.setpoint for d in self.drives), (0.,)*len(self.drives))

    @property
    def state(self):
        return self._state

    def _keys(self, target):
        return [()] + [(i, x) for i, x in enumerate(target) if x] + ([target] if all(target) and target else [])

    def expectation(self, target):
        keys = self._keys(target)
        n, total = self._stats.get((), (0, 0.))
        prior = total / n if n else 0.
        marginal = [((s + 4*prior)/(k+4)) for key in keys[1:] if len(key)==2
                    for k, s in [self._stats.get(key, (0, 0.))]]
        parent = sum(marginal)/len(marginal) if marginal else prior
        if target and all(target):
            k, s = self._stats.get(target, (0, 0.))
            return (s + 4*parent)/(k+4)
        return parent

    def _validate(self, event):
        if not isinstance(event, (Observation, Recall)) or not isinstance(event.id, str) or not event.id:
            raise ValueError("invalid event")
        if not isinstance(event.sources, tuple) or not all(isinstance(x, str) and x for x in event.sources):
            raise ValueError("invalid sources")
        if isinstance(event, Recall):
            if (not isinstance(event.trace, tuple) or len(event.trace) != 2
                    or bounded(event.trace[0]) != event.trace[0]):
                raise ValueError("invalid recall trace")
            unit(event.trace[1])
            return
        if bounded(event.elapsed, 0., 1000.) != event.elapsed or event.elapsed <= 0:
            raise ValueError("invalid elapsed simulation units")
        if not isinstance(event.target, tuple) or len(event.target) not in (0, 3) or not all(isinstance(x, str) for x in event.target):
            raise ValueError("invalid target")
        if event.fulfillment is not None:
            if not isinstance(event.fulfillment, tuple) or len(event.fulfillment) != len(self.drives):
                raise ValueError("invalid fulfillment vector")
            for x in event.fulfillment:
                unit(x)
        if event.progress is not None and bounded(event.progress) != event.progress:
            raise ValueError("invalid measured progress")
        if event.expected_override is not None:
            if bounded(event.expected_override) != event.expected_override or (event.progress is None and event.fulfillment is None):
                raise ValueError("invalid pending prediction outcome")

    def _step(self, event):
        s = self.state
        if isinstance(event, Recall):
            # No new external outcome, drive relief, prediction error or time tick.
            # The slow state follows the fast state on subsequent observation ticks.
            self._state = replace(s, e=(bounded(s.e[0] + .25*event.trace[0]),
                                        bounded(s.e[1] + .25*event.trace[1], 0., 1.)))
            return
        idle = tuple(bounded(x+d.drift*event.elapsed, 0., 1.) for x,d in zip(s.d,self.drives))
        current = idle if event.fulfillment is None else tuple(bounded(x-d.relief*r,0.,1.) for x,d,r in zip(idle,self.drives,event.fulfillment))
        q = tuple(x-d.setpoint for x,d in zip(current,self.drives))
        expected = outcome = error = None
        v = a = 0.
        if event.fulfillment is not None or event.progress is not None:
            improvement = sum((x-d.setpoint)**2-y*y for x,d,y in zip(idle,self.drives,q))/len(q)
            outcome = bounded(improvement + (event.progress or 0.))
            expected = self.expectation(event.target) if event.expected_override is None else event.expected_override
            error = outcome-expected
            v = bounded(.5*outcome+.5*error)
            a = bounded(.5*abs(error)+.5*sum(abs(x-y) for x,y in zip(q,s.q))/len(q),0.,1.)
            for key in self._keys(event.target):
                n,total = self._stats.get(key,(0,0.))
                self._stats[key] = (n+1,total+outcome)
        fast,slow = exp(-event.elapsed/3.),exp(-event.elapsed/20.)
        e = tuple(fast*x+(1-fast)*y for x,y in zip(s.e,(v,a)))
        mood = tuple(slow*x+(1-slow)*y for x,y in zip(s.mood,e))
        self._state = Snapshot(current,q,e,mood,expected,outcome,error,
                               (v,a) if outcome is not None else None)

    def apply(self, event):
        self._validate(event)
        if event.id in self._blocked or self._blocked.intersection(event.sources):
            raise ValueError("deleted source")
        if event.id in self._events:
            if self._events[event.id] != event:
                raise ValueError("conflicting event id")
            return self.state
        self._step(event)
        self._events[event.id] = event
        return self.state

    def delete_source(self, source):
        """Invalidate transitive event dependencies, then replay retained inputs."""
        if not isinstance(source,str) or not source:
            raise ValueError("invalid source")
        self._blocked.add(source)
        changed = True
        while changed:
            previous = len(self._blocked)
            self._blocked.update(e.id for e in self._events.values() if self._blocked.intersection(e.sources))
            changed = len(self._blocked) != previous
        self._events = {k:e for k,e in self._events.items() if k not in self._blocked}
        self._reset()
        for e in self._events.values():
            self._step(e)
        return self.state
