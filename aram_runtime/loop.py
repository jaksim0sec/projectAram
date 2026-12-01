"""Bounded, synchronous, operator-invoked turn coordinator. No scheduler or external tools."""
from copy import deepcopy
from dataclasses import dataclass
from threading import Event, Lock
from time import monotonic
from .context import build_context
from .protocol import parse_turn, PROTOCOL_VERSION
from .flat_protocol import compile_flat, WIRE
from .store import ContractError, dump, require

READS = ("experience.search", "experience.get", "context.get")
INDEPENDENT = ("experience.add", "working.patch")
STATE_WRITES = ("experience.reinterpret", "self.patch", "goal.upsert", "goal.close")


@dataclass(frozen=True)
class Policy:
    allow_memory: bool = False
    allow_state_updates: bool = False
    max_calls: int = 3
    input_budget: int = 16384
    output_budget: int = 8192
    total_budget: int = 73728
    max_seconds: float = 180

    def __post_init__(self):
        require(type(self.max_calls) is int and 1 <= self.max_calls <= 4, "invalid call limit")
        require(all(type(n) is int and 1 <= n <= 262144 for n in (self.input_budget, self.output_budget, self.total_budget)), "invalid budget")
        require(type(self.max_seconds) in (int, float) and 0 < self.max_seconds <= 180, "invalid time limit")

    @property
    def independent(self):
        return INDEPENDENT if self.allow_memory else ()

    @property
    def writes(self):
        return self.independent + (STATE_WRITES if self.allow_state_updates else ())


class BudgetView:
    def __init__(self, adapter, runtime):
        self.adapter, self.runtime = adapter, runtime
        self.unit = adapter.unit

    def measure(self, bundle):
        return self.adapter.measure(bundle | {"runtime": self.runtime})


def _read(store, sid, need, candidates):
    kind = need["kind"]
    if kind == "experience.search":
        return store.search(need["query"], tag=need.get("tag"), limit=need.get("limit", 8))
    if kind == "experience.get":
        require(set(need["ids"]) <= candidates, "experience id was not offered")
        return store.get(need["ids"])
    if "ids" in need:
        return [store.event(sid, eid) for eid in need["ids"]]
    return store.context_range(sid, need["start"], need["limit"])


def _validate_writes(proposals, allowed, request, detailed, goals):
    for p in proposals:
        kind, value = p["kind"], p["payload"]
        require(kind in allowed, "write not permitted")
        if kind == "experience.add":
            require(isinstance(value.get("observation"), str) and value["observation"].strip() and value["observation"] in request, "observation must quote current user event")
        elif kind == "working.patch":
            require(value and all(isinstance(v, str) and v.strip() and v in request for v in value.values()), "working values must quote current user event")
        elif kind == "experience.reinterpret":
            require(isinstance(value.get("id"), str) and value["id"] in detailed, "read experience details first")
        elif kind == "self.patch":
            refs = value.get("evidence")
            require(isinstance(refs, list) and all(isinstance(ref, str) and ref in detailed for ref in refs), "read evidence details first")
        elif kind == "goal.close":
            require(isinstance(value.get("id"), str) and value["id"] in goals, "goal must be visible")


class Runtime:
    def __init__(self, store, adapter, policy=Policy(), *, cognition=None):
        self.store, self.adapter, self.policy = store, adapter, policy
        require(cognition is None or cognition.store is store, "cognition must use the runtime store")
        require(cognition is None or not policy.writes, "V1 experimental context is read-only for model mutations")
        self.cognition = cognition
        self._lock, self._cancel = Lock(), Event()

    def stop(self):
        """May be called during a generation. Its uncommitted output will be discarded."""
        self._cancel.set()

    def run(self, session_id, event_id, *, expect_reply=True, observation=None, recall_query=None):
        if not self._lock.acquire(blocking=False):
            return {"status": "busy", "speech": [], "calls": 0, "receipts": []}
        self._cancel.clear()
        try:
            return self._run(session_id, event_id, expect_reply, observation, recall_query)
        finally:
            self._lock.release()

    def _run(self, sid, eid, expect_reply, measured_observation, recall_query):
        p, store, adapter = self.policy, self.store, self.adapter
        calls, spent = 0, 0
        observations, receipts = [], []
        candidates, detailed, seen_reads, keys = set(), set(), set(), set()
        deadline = monotonic() + p.max_seconds
        def check():
            require(not self._cancel.is_set(), "cancelled")
            require(monotonic() < deadline, "time budget exhausted")
        def result(status, speech=(), error=None):
            return {"status": status, "speech": list(speech), "calls": calls, "spent": spent, "unit": adapter.unit, "receipts": receipts, "error": error}
        try:
            require(type(expect_reply) is bool, "invalid reply mode")
            plan = None
            require(self.cognition is not None or (measured_observation is None and recall_query is None),
                    "cognition must be enabled for observations and recall")
            with store.transaction(write=self.cognition is not None):
                store.require_current(sid, eid)
                if self.cognition is not None:
                    check()
                    plan = self.cognition._prepare(sid, eid, measured_observation, recall_query)
                revision = store.revision()
            while calls < p.max_calls:
                check()
                limit = min(p.input_budget, p.total_budget - spent - p.output_budget)
                require(limit > 0, "total budget exhausted")
                runtime = {"protocolVersion": PROTOCOL_VERSION, "expectReply": expect_reply,
                           "reads": list(READS), "writes": list(p.writes), "independentWrites": list(p.independent),
                           "callsRemaining": p.max_calls-calls, "observations": deepcopy(observations)}
                def compose():
                    if plan is not None:
                        runtime["cognition"] = deepcopy(plan.projection)
                    view = BudgetView(adapter, runtime)
                    b = build_context(store, sid, eid, view, budget=limit) | {"runtime": runtime}
                    require(b["stateRevision"] == revision, "stale revision")
                    if plan is not None and plan.activation is not None:
                        b["stateRevision"] = revision + 1
                        require(adapter.measure(b) <= limit, "optional recall exceeds budget")
                    return b
                try:
                    bundle = compose()
                except ContractError as exc:
                    # Only an uncommitted selection may be omitted. Once delivered,
                    # the recall and its state projection are required context.
                    if (plan is None or plan.activation is None or str(exc) not in
                            ("required context exceeds budget", "context budget exceeded", "optional recall exceeds budget")):
                        raise
                    plan = plan.omit()
                    bundle = compose()
                units_in = adapter.measure(bundle)
                require(units_in <= limit, "input budget exhausted")
                if plan is not None and plan.activation is not None:
                    with store.transaction(write=True):
                        store.require_current(sid, eid)
                        require(store.revision() == revision, "stale revision")
                        check()
                        self.cognition._commit_recall(plan)
                        revision += 1
                        require(store.revision() == revision, "stale revision")
                    plan = plan.committed()
                check()
                require(store.revision() == revision, "stale revision before dispatch")
                spent += units_in
                calls += 1
                raw = adapter.generate(bundle)
                check()
                output = raw if isinstance(raw, str) else dump(raw)
                units = adapter.measure_output(output) if hasattr(adapter, "measure_output") else len(output.encode())
                spent += units
                require(units <= p.output_budget and spent <= p.total_budget, "output budget exhausted")
                wire = getattr(adapter, "wire_format", "json-v2")
                require(wire in ("json-v2", WIRE), "unknown wire format")
                turn = compile_flat(raw, bundle) if wire == WIRE else parse_turn(raw, expect_reply=expect_reply)
                route = turn["route"]
                proposals = turn.get("mutations", [])
                visible_goals = {g["id"] for g in bundle["goals"]}
                _validate_writes(proposals, p.independent if route == "finish" and turn["speech"] else p.writes,
                                 bundle["event"]["requestText"], detailed, visible_goals)
                new_keys = {item["localKey"] for item in proposals}
                require(not keys.intersection(new_keys), "mutation key reused in turn")
                keys.update(new_keys)
                check()
                if route == "finish":
                    receipts.extend(store.finish_turn(sid, eid, revision, turn["speech"], proposals))
                    return result("ok", turn["speech"])
                # Never dispatch work when no continuation call remains.
                require(calls < p.max_calls, "call budget exhausted")
                if route == "read":
                    need = turn["need"]
                    signature = dump(need)
                    require(signature not in seen_reads, "repeated read")
                    seen_reads.add(signature)
                    with store.transaction():
                        store.require_current(sid, eid)
                        require(store.revision() == revision, "stale revision")
                        try:
                            data = _read(store, sid, need, candidates)
                            observation = {"kind": need["kind"], "status": "ok", "data": data, "revision": revision}
                        except ContractError:
                            observation = {"kind": need["kind"], "status": "rejected", "error": "unavailable_or_out_of_scope", "revision": revision}
                    if observation["status"] == "ok" and need["kind"] == "experience.search":
                        candidates.update(item["id"] for item in data)
                    elif observation["status"] == "ok" and need["kind"] == "experience.get":
                        detailed.update(item["id"] for item in data)
                else:
                    with store.transaction(write=True):
                        store.require_current(sid, eid)
                        require(store.revision() == revision, "stale revision")
                        check()
                        applied = store._commit_batch(sid, eid, revision, proposals)
                    require(not any(item.get("invalidated") for item in applied), "invalidated mutation")
                    receipts.extend(applied)
                    # Store.commit bumps once on fresh writes; a concurrent write must not be accepted as ours.
                    revision += 1
                    require(store.revision() == revision, "stale revision or replay")
                    observation = {"kind": "mutation", "status": "ok", "data": applied, "revision": revision}
                observations.append(observation)
            return result("failed", error="call budget exhausted")
        except Exception as exc:
            # Do not echo model text or private store details on errors.
            return result("cancelled" if self._cancel.is_set() else "failed", error=type(exc).__name__)
