import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4


class ContractError(ValueError):
    pass


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def now():
    return datetime.now(timezone.utc).isoformat()


def require(condition, message):
    if not condition:
        raise ContractError(message)


def text(value, maximum=4096):
    require(isinstance(value, str) and 0 < len(value.strip()) and len(value) <= maximum, "invalid text")
    return value


SCHEMA = """
CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL);
INSERT INTO meta VALUES(1,0);
CREATE TABLE sessions (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, working TEXT NOT NULL DEFAULT '{}');
CREATE TABLE events (id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
 seq INTEGER NOT NULL, role TEXT NOT NULL CHECK(role IN ('user','assistant','observation')), content TEXT NOT NULL,
 ts TEXT NOT NULL, UNIQUE(session_id,seq));
CREATE TABLE experiences (id TEXT PRIMARY KEY, title TEXT NOT NULL, observation TEXT NOT NULL,
 original_interpretation TEXT NOT NULL, current_interpretation TEXT NOT NULL, occurred_at TEXT NOT NULL,
 recorded_at TEXT NOT NULL, version INTEGER NOT NULL);
CREATE TABLE experience_sources (experience_id TEXT REFERENCES experiences(id) ON DELETE CASCADE,
 event_id TEXT REFERENCES events(id) ON DELETE RESTRICT, PRIMARY KEY(experience_id,event_id));
CREATE TABLE experience_tags (experience_id TEXT REFERENCES experiences(id) ON DELETE CASCADE,
 tag TEXT NOT NULL, PRIMARY KEY(experience_id,tag));
CREATE INDEX tags_lookup ON experience_tags(tag,experience_id);
CREATE INDEX experiences_time ON experiences(occurred_at);
CREATE TABLE experience_versions (experience_id TEXT REFERENCES experiences(id) ON DELETE CASCADE,
 version INTEGER NOT NULL, interpretation TEXT NOT NULL, event_id TEXT REFERENCES events(id) ON DELETE RESTRICT,
 ts TEXT NOT NULL, PRIMARY KEY(experience_id,version));
CREATE TABLE self_state (key TEXT PRIMARY KEY, value TEXT NOT NULL, version INTEGER NOT NULL, evidence TEXT NOT NULL);
CREATE TABLE self_history (key TEXT NOT NULL, version INTEGER NOT NULL, value TEXT NOT NULL,
 evidence TEXT NOT NULL, event_id TEXT NOT NULL REFERENCES events(id) ON DELETE RESTRICT,
 ts TEXT NOT NULL, PRIMARY KEY(key,version));
CREATE TABLE goals (id TEXT PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('open','parked','closed')),
 version INTEGER NOT NULL, source_event TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE);
CREATE TABLE goal_sources (goal_id TEXT REFERENCES goals(id) ON DELETE CASCADE,
 event_id TEXT REFERENCES events(id) ON DELETE RESTRICT, PRIMARY KEY(goal_id,event_id));
CREATE INDEX goals_status ON goals(status);
CREATE TABLE receipts (event_id TEXT REFERENCES events(id) ON DELETE CASCADE, local_key TEXT NOT NULL,
 batch_hash TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY(event_id,local_key));
PRAGMA user_version=1;
"""
FTS = """
CREATE VIRTUAL TABLE experience_fts USING fts5(title, observation, current_interpretation, id UNINDEXED, tokenize='trigram');
INSERT INTO experience_fts SELECT title,observation,current_interpretation,id FROM experiences;
CREATE TRIGGER exp_ai AFTER INSERT ON experiences BEGIN
 INSERT INTO experience_fts VALUES(new.title,new.observation,new.current_interpretation,new.id); END;
CREATE TRIGGER exp_ad AFTER DELETE ON experiences BEGIN DELETE FROM experience_fts WHERE id=old.id; END;
CREATE TRIGGER exp_au AFTER UPDATE ON experiences BEGIN
 DELETE FROM experience_fts WHERE id=old.id;
 INSERT INTO experience_fts VALUES(new.title,new.observation,new.current_interpretation,new.id); END;
"""


class Store:
    """One local operator/profile. Raw context is session scoped; experience is profile scoped."""
    def __init__(self, path, *, use_fts=True):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=5000")
        self.db.execute("PRAGMA secure_delete=ON")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        require(version in (0, 1), "unsupported schema version")
        if version == 0:
            self.db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "COMMIT;")
        self.fts = bool(self.db.execute("SELECT 1 FROM sqlite_master WHERE name='experience_fts'").fetchone())
        if use_fts and not self.fts:
            try:
                self.db.executescript("BEGIN IMMEDIATE;" + FTS + "COMMIT;")
                self.fts = True
            except sqlite3.OperationalError as exc:
                if self.db.in_transaction:
                    self.db.rollback()
                if not any(s in str(exc).lower() for s in ("no such module", "no such tokenizer", "error in tokenizer")):
                    raise
        self.fts = self.fts and use_fts

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self, *, write=False):
        self.db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def revision(self):
        return self.db.execute("SELECT revision FROM meta WHERE id=1").fetchone()[0]

    def _bump(self):
        self.db.execute("UPDATE meta SET revision=revision+1 WHERE id=1")

    def session(self):
        sid = uuid4().hex
        with self.transaction(write=True):
            self.db.execute("INSERT INTO sessions(id,created_at) VALUES(?,?)", (sid, now()))
            self._bump()
        return sid

    def append(self, session_id, role, content):
        require(role in ("user", "assistant", "observation"), "invalid role")
        text(content, 65536)
        eid = uuid4().hex
        with self.transaction(write=True):
            require(self.db.execute("SELECT 1 FROM sessions WHERE id=?", (session_id,)).fetchone(), "unknown session")
            seq = self.db.execute("SELECT COALESCE(MAX(seq),0)+1 FROM events WHERE session_id=?", (session_id,)).fetchone()[0]
            self.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (eid, session_id, seq, role, content, now()))
            self._bump()
        return eid

    def event(self, session_id, event_id):
        row = self.db.execute("SELECT * FROM events WHERE session_id=? AND id=?", (session_id, event_id)).fetchone()
        require(row is not None, "unknown event in session")
        return dict(row)

    def context_range(self, session_id, start=1, limit=20):
        require(type(start) is int and start >= 1 and type(limit) is int and 1 <= limit <= 20, "invalid range")
        return [dict(r) for r in self.db.execute("SELECT * FROM events WHERE session_id=? AND seq>=? ORDER BY seq LIMIT ?", (session_id, start, limit))]

    def search(self, query="", *, tag=None, limit=8):
        require(isinstance(query, str) and len(query) <= 160 and type(limit) is int and 1 <= limit <= 8, "invalid search")
        require(tag is None or isinstance(tag, str) and 0 < len(tag) <= 48, "invalid tag")
        tag_sql = " AND EXISTS(SELECT 1 FROM experience_tags t WHERE t.experience_id=e.id AND t.tag=?)" if tag is not None else ""
        cols = "e.id,e.title,e.occurred_at,substr(e.observation,1,100) AS excerpt"
        params = []
        if query and self.fts and len(query) >= 3:
            sql = f"SELECT {cols} FROM experience_fts JOIN experiences e ON e.id=experience_fts.id WHERE experience_fts MATCH ?"
            params.append('"' + query.replace('"', '""') + '"')
            order = "bm25(experience_fts),e.occurred_at DESC,e.id"
        else:
            sql = f"SELECT {cols} FROM experiences e WHERE 1=1"
            if query:
                sql += " AND instr(lower(e.title||' '||e.observation||' '||e.current_interpretation),lower(?))>0"
                params.append(query)
            order = "e.occurred_at DESC,e.id"
        if tag is not None:
            params.append(tag)
        rows = self.db.execute(sql + tag_sql + " ORDER BY " + order + " LIMIT ?", (*params, limit)).fetchall()
        return [dict(r) | {"tags": self._tags(r["id"])} for r in rows]

    def _tags(self, eid):
        return [r[0] for r in self.db.execute("SELECT tag FROM experience_tags WHERE experience_id=? ORDER BY tag", (eid,))]

    def get(self, ids):
        require(isinstance(ids, list) and 1 <= len(ids) <= 3 and all(isinstance(i, str) for i in ids), "invalid ids")
        result = []
        for eid in ids:
            row = self.db.execute("SELECT * FROM experiences WHERE id=?", (eid,)).fetchone()
            require(row is not None, "unknown experience")
            refs = [r[0] for r in self.db.execute("SELECT event_id FROM experience_sources WHERE experience_id=? ORDER BY event_id", (eid,))]
            result.append(dict(row) | {"tags": self._tags(eid), "source_refs": refs})
        return result

    def commit(self, session_id, event_id, expected_revision, proposals):
        """Operator/test supplied proposals; model requests must pass the runtime boundary."""
        with self.transaction(write=True):
            return self._commit_batch(session_id, event_id, expected_revision, proposals)

    def _commit_batch(self, session_id, event_id, expected_revision, proposals):
        """Caller owns the write transaction; never expose directly to a model."""
        require(type(expected_revision) is int and isinstance(proposals, list) and 1 <= len(proposals) <= 8, "invalid batch")
        require(all(isinstance(p, dict) and set(p) == {"kind", "localKey", "payload"} and isinstance(p["payload"], dict) for p in proposals), "invalid proposal")
        keys = [text(p["localKey"], 64) for p in proposals]
        require(len(set(keys)) == len(keys) and "__runtime_finish__" not in keys, "duplicate or reserved local key")
        fingerprint = hashlib.sha256(dump(proposals).encode()).hexdigest()
        require(len(dump(proposals).encode()) <= 32768, "batch too large")
        event = self.event(session_id, event_id)
        require(event["role"] == "user", "operator user event required")
        receipts = [self.db.execute("SELECT * FROM receipts WHERE event_id=? AND local_key=?", (event_id, k)).fetchone() for k in keys]
        if any(receipts):
            require(all(r and r["batch_hash"] == fingerprint for r in receipts), "receipt conflict")
            return [json.loads(r["result"]) for r in receipts]
        require(self.revision() == expected_revision, "stale revision")
        results = [self._apply(session_id, event, p) for p in proposals]
        for key, result in zip(keys, results):
            self.db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (event_id, key, fingerprint, dump(result)))
        self._bump()
        return results

    def require_current(self, session_id, event_id):
        event = self.event(session_id, event_id)
        latest = self.db.execute("SELECT MAX(seq) FROM events WHERE session_id=?", (session_id,)).fetchone()[0]
        require(event["role"] == "user" and event["seq"] == latest, "event is no longer current")
        require(not self.db.execute("SELECT 1 FROM receipts WHERE event_id=? AND local_key='__runtime_finish__'", (event_id,)).fetchone(), "turn already finished")
        return event

    def finish_turn(self, session_id, event_id, revision, speech, proposals=()):
        """Atomically commit optional independent mutations and zero or more assistant events."""
        with self.transaction(write=True):
            event = self.require_current(session_id, event_id)
            require(self.revision() == revision, "stale revision")
            results = self._commit_batch(session_id, event_id, revision, proposals) if proposals else []
            require(not any(r.get("invalidated") for r in results), "invalidated mutation")
            for offset, message in enumerate(speech, 1):
                self.db.execute("INSERT INTO events VALUES(?,?,?,?,?,?)", (uuid4().hex, session_id, event["seq"]+offset, "assistant", text(message, 4096), now()))
            self.db.execute("INSERT INTO receipts VALUES(?,?,?,?)", (event_id, "__runtime_finish__", "finish", dump({"kind": "finish"})))
            self._bump()
            return results

    def _apply(self, sid, event, proposal):
        p, kind = proposal["payload"], proposal["kind"]
        if kind == "working.patch":
            require(p and set(p) <= {"topic", "constraints", "referents", "agreements", "questions"}, "unknown working field")
            require(all(isinstance(v, str) and len(v) <= 2048 for v in p.values()), "invalid working value")
            current = json.loads(self.db.execute("SELECT working FROM sessions WHERE id=?", (sid,)).fetchone()[0])
            current.update({k: {"value": v, "source_ref": event["id"]} for k, v in p.items()})
            self.db.execute("UPDATE sessions SET working=? WHERE id=?", (dump(current), sid))
            return {"kind": kind}
        if kind == "experience.add":
            require(set(p) == {"title", "observation", "interpretation", "tags"}, "invalid experience fields")
            title, observation, interpretation = text(p["title"], 160), text(p["observation"]), text(p["interpretation"])
            require(isinstance(p["tags"], list) and len(p["tags"]) <= 12, "invalid tags")
            tags = sorted(set(text(t, 48).lower() if isinstance(t, str) and t.lower() in ("knowledge", "experience") else text(t, 48) for t in p["tags"]))
            require(not {"knowledge", "experience"} <= set(tags), "separate knowledge and experience records")
            eid = uuid4().hex
            self.db.execute("INSERT INTO experiences VALUES(?,?,?,?,?,?,?,1)", (eid, title, observation, interpretation, interpretation, event["ts"], now()))
            self.db.execute("INSERT INTO experience_sources VALUES(?,?)", (eid, event["id"]))
            self.db.executemany("INSERT INTO experience_tags VALUES(?,?)", [(eid, t) for t in tags])
            self.db.execute("INSERT INTO experience_versions VALUES(?,1,?,?,?)", (eid, interpretation, event["id"], now()))
            return {"kind": kind, "id": eid, "version": 1}
        if kind == "experience.reinterpret":
            require(set(p) == {"id", "version", "interpretation"} and type(p["version"]) is int, "invalid reinterpretation")
            eid, v, value = p["id"], p["version"], text(p["interpretation"])
            row = self.get([eid])[0]
            require(row["version"] == v, "stale experience version")
            self.db.execute("UPDATE experiences SET current_interpretation=?,version=? WHERE id=?", (value, v+1, eid))
            self.db.execute("INSERT OR IGNORE INTO experience_sources VALUES(?,?)", (eid, event["id"]))
            self.db.execute("INSERT INTO experience_versions VALUES(?,?,?,?,?)", (eid, v+1, value, event["id"], now()))
            return {"kind": kind, "id": eid, "version": v+1}
        if kind == "self.patch":
            require(set(p) == {"key", "value", "version", "evidence"} and p["key"] in ("style", "preferences", "perspective") and type(p["version"]) is int, "invalid self field")
            key, value, version = p["key"], text(p["value"], 480), p["version"]
            evidence = p["evidence"]
            require(isinstance(evidence, list) and 2 <= len(evidence) <= 8 and all(isinstance(i, str) for i in evidence) and len(set(evidence)) == len(evidence), "insufficient distinct evidence")
            sessions = set()
            for eid in evidence:
                rows = self.db.execute("SELECT e.session_id FROM experience_sources s JOIN events e ON e.id=s.event_id WHERE s.experience_id=?", (eid,)).fetchall()
                require(rows, "unknown evidence")
                if len({r[0] for r in rows}) == 1:
                    sessions.add(rows[0][0])
            require(len(sessions) >= 2, "independent session evidence required")
            old = self.db.execute("SELECT version FROM self_state WHERE key=?", (key,)).fetchone()
            require(version == (old[0] if old else 0), "stale self version")
            self.db.execute("INSERT INTO self_state VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,version=excluded.version,evidence=excluded.evidence", (key, value, version+1, dump(evidence)))
            self.db.execute("INSERT INTO self_history VALUES(?,?,?,?,?,?)", (key, version+1, value, dump(evidence), event["id"], now()))
            return {"kind": kind, "key": key, "version": version+1}
        if kind == "goal.upsert":
            require(set(p) == {"title"}, "invalid goal fields")
            title = text(p["title"], 160)
            require(self.db.execute("SELECT count(*) FROM goals WHERE status!='closed'").fetchone()[0] < 16, "goal capacity reached")
            gid = uuid4().hex
            self.db.execute("INSERT INTO goals VALUES(?,?,'open',1,?)", (gid, title, event["id"]))
            self.db.execute("INSERT INTO goal_sources VALUES(?,?)", (gid, event["id"]))
            return {"kind": kind, "id": gid, "version": 1}
        if kind == "goal.close":
            require(set(p) == {"id", "version"} and isinstance(p["id"], str) and type(p["version"]) is int, "invalid goal fields")
            row = self.db.execute("SELECT version,status FROM goals WHERE id=?", (p["id"],)).fetchone()
            require(row and row["version"] == p["version"] and row["status"] != "closed", "unknown or stale goal")
            self.db.execute("UPDATE goals SET status='closed',version=version+1 WHERE id=?", (p["id"],))
            self.db.execute("INSERT OR IGNORE INTO goal_sources VALUES(?,?)", (p["id"], event["id"]))
            return {"kind": kind, "id": p["id"], "version": p["version"]+1}
        raise ContractError("unsupported mutation")

    def _invalidate(self, ids, affected, goal_ids=()):
        for key in affected:
            self.db.execute("DELETE FROM self_history WHERE key=?", (key,))
            self.db.execute("DELETE FROM self_state WHERE key=?", (key,))
        for eid in ids:
            self.db.execute("DELETE FROM experiences WHERE id=?", (eid,))
        for gid in goal_ids:
            self.db.execute("DELETE FROM goals WHERE id=?", (gid,))
        # Preserve replay protection but do not return stale record identifiers.
        for r in self.db.execute("SELECT event_id,local_key,result FROM receipts").fetchall():
            value = json.loads(r["result"])
            if value.get("id") in ids or value.get("id") in goal_ids or value.get("key") in affected:
                self.db.execute("UPDATE receipts SET result=? WHERE event_id=? AND local_key=?", (dump({"kind": value["kind"], "invalidated": True}), r["event_id"], r["local_key"]))

    def delete_experience(self, eid):
        """Operator deletion of a derived memory. Source conversation remains unless purged separately."""
        with self.transaction(write=True):
            self.get([eid])
            affected = {r["key"] for r in self.db.execute("SELECT key,evidence FROM self_history") if eid in json.loads(r["evidence"])}
            self._invalidate({eid}, affected)
            self._bump()

    def purge_session(self, sid):
        """Operator-only whole-session deletion; conservative invalidation of dependent derived state."""
        with self.transaction(write=True):
            require(self.db.execute("SELECT 1 FROM sessions WHERE id=?", (sid,)).fetchone(), "unknown session")
            ids = {r[0] for r in self.db.execute("SELECT DISTINCT s.experience_id FROM experience_sources s JOIN events e ON e.id=s.event_id WHERE e.session_id=?", (sid,))}
            affected = {r["key"] for r in self.db.execute("SELECT h.key,h.evidence,e.session_id FROM self_history h JOIN events e ON e.id=h.event_id") if r["session_id"] == sid or ids.intersection(json.loads(r["evidence"]))}
            goals = {r[0] for r in self.db.execute("SELECT DISTINCT g.goal_id FROM goal_sources g JOIN events e ON e.id=g.event_id WHERE e.session_id=?", (sid,))}
            self._invalidate(ids, affected, goals)
            self.db.execute("DELETE FROM sessions WHERE id=?", (sid,))
            self._bump()
