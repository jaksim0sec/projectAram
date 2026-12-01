"""Opt-in, synthetic-only V1 state/recall bridge for the existing SQLite runtime."""
import json
from dataclasses import asdict, dataclass, replace
from .dynamics import Dynamics, Observation, Recall, bounded
from .store import dump, require, text
from .observation import ObservedTurn, compile_observation
from hashlib import sha256

POLICY_VERSION = "affect-v1.4"
TRAJECTORY_VERSION = 1
TIME_UNIT = "synthetic_tick"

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
    """CREATE TABLE IF NOT EXISTS cognition_predictions (
        id TEXT PRIMARY KEY, origin_event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        target TEXT NOT NULL, expected REAL NOT NULL, status TEXT NOT NULL
        CHECK(status IN ('pending','resolved','cancelled')),
        result_event_id TEXT UNIQUE REFERENCES events(id) ON DELETE CASCADE,
        CHECK((status='resolved')=(result_event_id IS NOT NULL)))""",
    """CREATE TABLE IF NOT EXISTS cognition_kinds (
        kind TEXT PRIMARY KEY, review TEXT NOT NULL)""",
    # Conservative invalidation: a removed source may affect later expectations,
    # category approvals, and selection decisions. Never retain stale predictions.
    """CREATE TRIGGER IF NOT EXISTS cognition_invalidate_observation_v2 BEFORE DELETE ON cognition_steps
        WHEN OLD.kind='observation' BEGIN
        DELETE FROM cognition_predictions;
        DELETE FROM cognition_kinds;
        DELETE FROM cognition_steps WHERE kind='recall';
        END""",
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
        config = dump({"version": 2, "policy": POLICY_VERSION, "timeUnit": TIME_UNIT,
                       "drives": [asdict(d) for d in self.drives]})
        legacy = dump({"version": 1, "drives": [asdict(d) for d in self.drives]})
        prior = dump({"version": 2, "policy": "affect-v1.2", "timeUnit": TIME_UNIT,
                      "drives": [asdict(d) for d in self.drives]})
        previous = dump({"version": 2, "policy": "affect-v1.3", "timeUnit": TIME_UNIT,
                         "drives": [asdict(d) for d in self.drives]})
        with store.transaction(write=True):
            for sql in SCHEMA:
                store.db.execute(sql)
            row = store.db.execute("SELECT config FROM cognition_meta WHERE id=1").fetchone()
            require(row is None or row[0] in (config, legacy, prior, previous), "cognition configuration mismatch")
            if row is None:
                store.db.execute("INSERT INTO cognition_meta VALUES(1,?)", (config,))
            elif row[0] in (legacy, prior, previous):
                # Old approvals lack per-observation review provenance. Keep observations,
                # conservatively discard predictions/approvals and affected selection history.
                if row[0] == prior:
                    store.db.execute("DELETE FROM cognition_predictions")
                    store.db.execute("DELETE FROM cognition_kinds")
                    store.db.execute("DELETE FROM cognition_steps WHERE kind='recall'")
                store.db.execute("UPDATE cognition_meta SET config=? WHERE id=1", (config,))
                store._bump()

    def _replay(self, trajectory=None):
        engine, traces = Dynamics(self.drives), {}
        reviews = {r["kind"]: json.loads(r["review"]) for r in self.store.db.execute("SELECT * FROM cognition_kinds")}
        for row in self.store.db.execute("SELECT * FROM cognition_steps ORDER BY seq"):
            eid = row["event_id"]
            before = asdict(engine.state) if trajectory is not None else None
            evidence = None
            prediction = None
            effective_target = None
            if row["kind"] == "observation":
                p = json.loads(row["payload"])
                evidence = p.pop("evidence", None)
                p["target"] = tuple(p["target"])
                if evidence and evidence["proposal"]["status"] == "other":
                    kind = evidence["proposal"]["kind"]
                    review = reviews.get(kind, {})
                    if (evidence.get("kindReview") is None or
                            evidence.get("kindReview") != review.get("revision")):
                        p["target"] = p["target"][:2] + ("other",)
                effective_target = p["target"]
                if p["fulfillment"] is not None:
                    p["fulfillment"] = tuple(p["fulfillment"])
                pr = self.store.db.execute("SELECT id,expected FROM cognition_predictions WHERE result_event_id=?", (eid,)).fetchone()
                if pr:
                    prediction = dict(pr)
                    p["expected_override"] = pr["expected"]
                traces[eid] = contribution(engine.apply(Observation(id=eid, **p)))
            else:
                trace = traces.get(row["origin_event_id"])
                require(trace is not None, "recall source not replayable")
                engine.apply(Recall("recall:"+eid, trace, (eid, row["experience_id"], row["origin_event_id"])))
            if trajectory is not None:
                trajectory.append({"seq": row["seq"], "kind": row["kind"], "eventId": eid,
                    "experienceId": row["experience_id"], "originEventId": row["origin_event_id"],
                    "input": json.loads(row["payload"]), "effectiveTarget": effective_target,
                    "prediction": prediction, "before": before, "after": asdict(engine.state)})
        return engine, traces

    def snapshot(self):
        """Read numeric state for operator/tests; never a model write capability."""
        with self.store.transaction():
            return self._replay()[0].state


    def trajectory(self):
        """Operator-only replay export; derived on demand, not an immutable backup."""
        with self.store.transaction():
            steps = []
            self._replay(steps)
            config = json.loads(self.store.db.execute("SELECT config FROM cognition_meta WHERE id=1").fetchone()[0])
            data = {"schemaVersion": TRAJECTORY_VERSION, "policyVersion": POLICY_VERSION,
                    "timeUnit": TIME_UNIT, "config": config, "revision": self.store.revision(),
                    "steps": steps, "predictions": [dict(r) for r in self.store.db.execute(
                        "SELECT * FROM cognition_predictions ORDER BY id")],
                    "kindReviews": [dict(r) for r in self.store.db.execute("SELECT * FROM cognition_kinds ORDER BY kind")]}
            return data | {"digest": sha256(dump(data).encode()).hexdigest()}

    def predict(self, prediction_id, origin_event_id, target):
        """Freeze the current statistical expectation for a specific future event."""
        text(prediction_id, 64)
        require(isinstance(target, tuple) and len(target) == 3 and all(isinstance(x, str) and len(x)<=64 for x in target),
                "invalid prediction target")
        s = self.store
        with s.transaction(write=True):
            existing = s.db.execute("SELECT * FROM cognition_predictions WHERE id=?", (prediction_id,)).fetchone()
            if existing:
                require(existing["origin_event_id"] == origin_event_id and existing["target"] == dump(target), "prediction conflict")
                return dict(existing)
            latest = s.db.execute("SELECT event_id FROM cognition_steps WHERE kind='observation' ORDER BY seq DESC LIMIT 1").fetchone()
            require(latest is not None and latest[0] == origin_event_id, "prediction needs current observed source")
            expected = self._replay()[0].expectation(target)
            s.db.execute("INSERT INTO cognition_predictions VALUES(?,?,?,?,'pending',NULL)",
                         (prediction_id, origin_event_id, dump(target), expected))
            s._bump()
            return dict(s.db.execute("SELECT * FROM cognition_predictions WHERE id=?", (prediction_id,)).fetchone())

    def cancel_prediction(self, prediction_id):
        s = self.store
        with s.transaction(write=True):
            row = s.db.execute("SELECT status FROM cognition_predictions WHERE id=?", (prediction_id,)).fetchone()
            require(row is not None and row[0] != "resolved", "prediction unavailable for cancellation")
            if row[0] == "pending":
                s.db.execute("UPDATE cognition_predictions SET status='cancelled' WHERE id=?", (prediction_id,))
                s._bump()

    def _compile(self, sid, eid, value):
        if isinstance(value, ObservedTurn):
            event = self.store.event(sid, eid)
            approved = {r["kind"]: json.loads(r["review"]) for r in self.store.db.execute("SELECT * FROM cognition_kinds")}
            observation, evidence = compile_observation(eid, event["content"], value, approved)
            p = evidence["proposal"]
            if p["status"] == "other" and p["kind"] in approved:
                evidence["kindReview"] = approved[p["kind"]]["revision"]
            return observation, evidence, value.prediction_id
        require(isinstance(value, Observation) and value.expected_override is None, "operator observation required")
        return value, None, None

    def _payload(self, observation, evidence):
        p = {"elapsed": observation.elapsed, "fulfillment": observation.fulfillment,
             "target": observation.target, "progress": observation.progress}
        if evidence is not None:
            p["evidence"] = evidence
        return dump(p)

    def other_candidates(self):
        """Evidence-backed candidate counts; no automatic promotion or reward."""
        with self.store.transaction():
            return self._other_candidates()

    def _other_candidates(self):
        result = {}
        for row in self.store.db.execute("""SELECT c.event_id,c.payload,e.session_id FROM cognition_steps c
                                            JOIN events e ON e.id=c.event_id WHERE c.kind='observation'"""):
            evidence = json.loads(row["payload"]).get("evidence")
            p = evidence["proposal"] if evidence else None
            if p and p["status"] == "other":
                item = result.setdefault(p["kind"], {"events": [], "sessions": set()})
                item["events"].append(row["event_id"])
                item["sessions"].add(row["session_id"])
        return {k: {"events": v["events"], "sessionCount": len(v["sessions"])}
                for k,v in sorted(result.items())}

    def review_kind(self, kind, *, review, heldout_evidence):
        """Operator attestation, not proof of semantic or predictive quality."""
        text(review, 1024)
        text(heldout_evidence, 1024)
        s = self.store
        with s.transaction(write=True):
            candidate = self._other_candidates().get(kind)
            require(candidate and len(candidate["events"]) >= 5 and candidate["sessionCount"] >= 3,
                    "insufficient independent evidence")
            require(not s.db.execute("SELECT 1 FROM cognition_kinds WHERE kind=?", (kind,)).fetchone(),
                    "kind already reviewed")
            s.db.execute("INSERT INTO cognition_kinds VALUES(?,?)", (kind, dump({
                "review": review, "heldoutEvidence": heldout_evidence, "sourceEvents": candidate["events"],
                "revision": s.revision()+1})))
            s._bump()

    def revoke_kind(self, kind):
        """Revoke approval; keep raw observations and replay affected classifications."""
        s = self.store
        with s.transaction(write=True):
            require(s.db.execute("SELECT 1 FROM cognition_kinds WHERE kind=?", (kind,)).fetchone(), "unknown reviewed kind")
            s.db.execute("DELETE FROM cognition_kinds WHERE kind=?", (kind,))
            s.db.execute("DELETE FROM cognition_predictions")
            s.db.execute("DELETE FROM cognition_steps WHERE kind='recall'")
            self._replay()
            s._bump()

    def _reset_locked(self):
        self.store.db.execute("DELETE FROM cognition_predictions")
        self.store.db.execute("DELETE FROM cognition_kinds")
        self.store.db.execute("DELETE FROM cognition_steps")
        self.store._bump()

    def reset(self):
        """Explicit operator reset of the cognitive journal, not raw conversation."""
        with self.store.transaction(write=True):
            self._reset_locked()

    def correct_observation(self, sid, eid, replacement):
        """Replace a synthetic measurement; discard all dependent recall/prediction decisions."""
        s = self.store
        with s.transaction(write=True):
            require(s.db.execute("SELECT 1 FROM cognition_steps WHERE kind='observation' AND event_id=?", (eid,)).fetchone(),
                    "unknown observation")
            s.event(sid, eid)
            s.db.execute("DELETE FROM cognition_predictions")
            s.db.execute("DELETE FROM cognition_steps WHERE kind='recall'")
            s.db.execute("DELETE FROM cognition_kinds")
            ob, evidence, prediction = self._compile(sid, eid, replacement)
            require(ob.id == eid and ob.sources == () and prediction is None, "invalid replacement")
            Dynamics(self.drives)._validate(ob)
            s.db.execute("UPDATE cognition_steps SET payload=? WHERE kind='observation' AND event_id=?", (self._payload(ob,evidence), eid))
            self._replay()
            s._bump()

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
        observation, evidence, prediction_id = self._compile(sid, eid, observation)
        require(isinstance(observation, Observation) and observation.id == eid and observation.sources == (),
                "independent observation bound to current event required")
        require(query is None or isinstance(query, str) and 0 < len(query.strip()) <= 160 and len(query) <= 160,
                "invalid optional recall query")
        payload = self._payload(observation, evidence)
        # Validation happens before the durable write, even for a retry.
        engine, traces = self._replay()
        engine._validate(observation)
        old = s.db.execute("SELECT payload FROM cognition_steps WHERE kind='observation' AND event_id=?", (eid,)).fetchone()
        linked = s.db.execute("SELECT id FROM cognition_predictions WHERE result_event_id=?", (eid,)).fetchone()
        if old:
            require(old[0] == payload and (linked[0] if linked else None) == prediction_id, "conflicting observation retry")
            latest = s.db.execute("SELECT event_id FROM cognition_steps WHERE kind='observation' ORDER BY seq DESC LIMIT 1").fetchone()
            require(latest is not None and latest[0] == eid, "stale cognition retry")
        else:
            if prediction_id is not None:
                text(prediction_id, 64)
                pr = s.db.execute("SELECT * FROM cognition_predictions WHERE id=?", (prediction_id,)).fetchone()
                require(pr and pr["status"] == "pending" and pr["origin_event_id"] != eid
                        and pr["target"] == dump(observation.target), "prediction unavailable or target mismatch")
                require(observation.progress is not None or observation.fulfillment is not None, "prediction needs independent outcome")
                observation = replace(observation, expected_override=pr["expected"])
                s.db.execute("UPDATE cognition_predictions SET status='resolved',result_event_id=? WHERE id=?", (eid,prediction_id))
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
            # Knowledge uses the existing explicit, affect-independent read path.
            # Do not turn a retrieved definition or claim into an affective replay.
            if memory["id"] in recent or "knowledge" in memory["tags"]:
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
