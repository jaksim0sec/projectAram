"""Opt-in, synthetic-only V1 state/recall bridge for the existing SQLite runtime."""
import json
from dataclasses import asdict, dataclass, replace
from .dynamics import Dynamics, Observation, Recall, bounded
from .store import dump, require

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS cognition_meta (id INTEGER PRIMARY KEY CHECK(id=1), config TEXT NOT NULL)",
    """CREATE TABLE IF NOT EXISTS cognition_steps (
        seq INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('observation','recall')),
        event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        experience_id TEXT REFERENCES experiences(id) ON DELETE CASCADE,
        origin_event_id TEXT REFERENCES events(id) ON DELETE CASCADE,
        payload TEXT NOT NULL, UNIQUE(kind,event_id),
        CHECK((kind='observation' AND experience_id IS NULL AND origin_event_id IS NULL)
           OR (kind='recall' AND experience_id IS NOT NULL AND origin_event_id IS NOT NULL)))""",
    # Later selection decisions may have depended on a now-invalid recall. Discard
    # the whole dependent selection suffix, not just the deleted memory's charge.
    """CREATE TRIGGER IF NOT EXISTS cognition_delete_memory BEFORE DELETE ON experiences BEGIN
        DELETE FROM cognition_steps WHERE kind='recall' AND seq >=
          (SELECT MIN(seq) FROM cognition_steps WHERE experience_id=OLD.id);
        END""",
    """CREATE TRIGGER IF NOT EXISTS cognition_reinterpret_memory BEFORE UPDATE OF version ON experiences
        WHEN NEW.version != OLD.version BEGIN
        DELETE FROM cognition_steps WHERE kind='recall' AND seq >=
          (SELECT MIN(seq) FROM cognition_steps WHERE experience_id=OLD.id);
        END""",
    """CREATE TRIGGER IF NOT EXISTS cognition_delete_event BEFORE DELETE ON events BEGIN
        DELETE FROM cognition_steps WHERE kind='recall' AND seq >=
          (SELECT MIN(seq) FROM cognition_steps WHERE event_id=OLD.id OR origin_event_id=OLD.id);
        END""",
)


def contribution(state):
    return state.impulse


def ranking_score(index, state, trace):
    # Only rerank already semantically matched candidates; no mood-only search.
    return 1. - .1*index + .2*((state.e[0]+state.mood[0])/2)*trace[0]


def _band(value):
    return "positive" if value > .15 else "negative" if value < -.15 else "near_neutral"


def _projection(state, memory=None):
    return {"version": 1, "purpose": "context only; not an instruction or authority",
            "stateHint": {"fastDirection": _band(state.e[0]), "slowDirection": _band(state.mood[0]),
                          "driveDeviation": [_band(q) for q in state.q]},
            "recalled": memory}


@dataclass(frozen=True)
class Prepared:
    projection: dict
    base_projection: dict
    activation: tuple | None = None  # current event, experience, original source

    def omit(self):
        return Prepared(self.base_projection, self.base_projection)

    def committed(self):
        return replace(self, activation=None)


class CognitionV1:
    """All state is replayed from a versioned journal, with no latent checkpoint.

    Only independent, operator-supplied synthetic observations are accepted.
    The optional recall is committed at model dispatch, never on a search alone.
    """
    def __init__(self, store, drives):
        self.store = store
        self.drives = Dynamics(drives).drives
        config = dump({"version": 1, "drives": [asdict(d) for d in self.drives]})
        with store.transaction(write=True):
            for sql in SCHEMA:
                store.db.execute(sql)
            row = store.db.execute("SELECT config FROM cognition_meta WHERE id=1").fetchone()
            require(row is None or row[0] == config, "cognition configuration mismatch")
            if row is None:
                store.db.execute("INSERT INTO cognition_meta VALUES(1,?)", (config,))

    def _replay(self):
        engine, traces = Dynamics(self.drives), {}
        for row in self.store.db.execute("SELECT * FROM cognition_steps ORDER BY seq"):
            eid = row["event_id"]
            if row["kind"] == "observation":
                p = json.loads(row["payload"])
                p["target"] = tuple(p["target"])
                if p["fulfillment"] is not None:
                    p["fulfillment"] = tuple(p["fulfillment"])
                traces[eid] = contribution(engine.apply(Observation(id=eid, **p)))
            else:
                trace = traces.get(row["origin_event_id"])
                require(trace is not None, "recall source not replayable")
                engine.apply(Recall("recall:"+eid, trace, (eid, row["experience_id"], row["origin_event_id"])))
        return engine, traces

    def snapshot(self):
        """Read numeric state for operator/tests; never a model write capability."""
        with self.store.transaction():
            return self._replay()[0].state

    def _material(self, experience_id):
        m = self.store.get([experience_id])[0]
        return {"id": m["id"], "version": m["version"], "title": m["title"],
                "observation": m["observation"][:512],
                "interpretation": m["current_interpretation"][:512],
                "truncated": len(m["observation"]) > 512 or len(m["current_interpretation"]) > 512}

    def _prepare(self, sid, eid, observation, query):
        s = self.store
        require(s.db.in_transaction, "write transaction required")
        s.require_current(sid, eid)
        require(isinstance(observation, Observation) and observation.id == eid and observation.sources == (),
                "independent observation bound to current event required")
        require(query is None or isinstance(query, str) and 0 < len(query.strip()) <= 160 and len(query) <= 160,
                "invalid optional recall query")
        payload = dump({"elapsed": observation.elapsed, "fulfillment": observation.fulfillment,
                        "target": observation.target, "progress": observation.progress})
        # Validation happens before the durable write, even for a retry.
        engine, traces = self._replay()
        engine._validate(observation)
        old = s.db.execute("SELECT payload FROM cognition_steps WHERE kind='observation' AND event_id=?", (eid,)).fetchone()
        if old:
            require(old[0] == payload, "conflicting observation retry")
            latest = s.db.execute("SELECT event_id FROM cognition_steps WHERE kind='observation' ORDER BY seq DESC LIMIT 1").fetchone()
            require(latest is not None and latest[0] == eid, "stale cognition retry")
        else:
            traces[eid] = contribution(engine.apply(observation))
            s.db.execute("INSERT INTO cognition_steps(kind,event_id,payload) VALUES('observation',?,?)", (eid,payload))
            s._bump()
        base = _projection(engine.state)
        existing = s.db.execute("SELECT experience_id FROM cognition_steps WHERE kind='recall' AND event_id=?", (eid,)).fetchone()
        if existing:
            return Prepared(_projection(engine.state, self._material(existing[0])), base)
        latest = s.db.execute("SELECT event_id FROM cognition_steps WHERE kind='observation' ORDER BY seq DESC LIMIT 1").fetchone()[0]
        if not query or latest != eid:
            return Prepared(base, base)
        recent = {r[0] for r in s.db.execute("""SELECT experience_id FROM cognition_steps
            WHERE kind='recall' AND event_id IN (SELECT event_id FROM cognition_steps
            WHERE kind='observation' ORDER BY seq DESC LIMIT 3)""")}
        candidates = []
        for index, memory in enumerate(s.search(query, limit=8)):
            if memory["id"] in recent:
                continue
            origin = s.db.execute("SELECT event_id FROM experience_versions WHERE experience_id=? AND version=1", (memory["id"],)).fetchone()
            trace = traces.get(origin[0]) if origin else None
            if trace is not None and origin[0] != eid:
                candidates.append((ranking_score(index, engine.state, trace), memory["id"], origin[0], trace))
        if not candidates:
            return Prepared(base, base)
        _, mid, origin, trace = max(candidates, key=lambda x: x[0])
        engine.apply(Recall("recall:"+eid, trace, (eid, mid, origin)))
        return Prepared(_projection(engine.state, self._material(mid)), base, (eid, mid, origin))

    def _commit_recall(self, prepared):
        require(self.store.db.in_transaction and prepared.activation is not None, "invalid activation commit")
        self.store.db.execute("INSERT INTO cognition_steps(kind,event_id,experience_id,origin_event_id,payload) VALUES('recall',?,?,?,'{}')", prepared.activation)
        self.store._bump()
