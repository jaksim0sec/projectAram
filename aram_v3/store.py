"""Durable event journal and rebuildable memory index (SQLite, standard library)."""
from __future__ import annotations

import json
import sqlite3
import threading
import unicodedata
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

APP = 0x41524D33
SCHEMA = 2
MEMORY_KINDS = ("input", "say", "note", "lesson", "feedback")


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def stamp(seconds):
    return datetime.fromtimestamp(seconds).strftime("%Y-%m-%d %H:%M:%S")


class Journal:
    def __init__(self, path, clock):
        self.clock = clock
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=10)
        self.db.row_factory = sqlite3.Row
        try:
            app = self.db.execute("pragma application_id").fetchone()[0]
            version = self.db.execute("pragma user_version").fetchone()[0]
            if app not in (0, APP) or (not app and self.db.execute(
                    "select 1 from sqlite_master where type='table'").fetchone()):
                raise ValueError("Not an Aram V3 database")
            if app and version not in (1, SCHEMA):
                raise ValueError(f"Unsupported V3 schema {version}")
            self.db.execute("pragma journal_mode=WAL")
            self.db.execute("pragma synchronous=FULL")
            # All existing v1 event IDs, bodies, timestamps and checkpoint are kept.
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL,
                    actor TEXT, kind TEXT, body TEXT, norm TEXT);
                CREATE TRIGGER IF NOT EXISTS immutable BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable'); END;
                CREATE TRIGGER IF NOT EXISTS permanent BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable'); END;
                CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT);
                CREATE TABLE IF NOT EXISTS delivered(input_id INTEGER PRIMARY KEY,boundary INTEGER);
                CREATE INDEX IF NOT EXISTS event_kind_id ON events(kind,id);
                CREATE INDEX IF NOT EXISTS note_norm ON events(norm) WHERE kind='note';
                CREATE TABLE IF NOT EXISTS superseded(old_id INTEGER PRIMARY KEY,new_id INTEGER NOT NULL);
            """)
            try:
                self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(norm, tokenize='trigram')")
                self.fts = True
            except sqlite3.OperationalError:
                self.fts = False  # older bundled SQLite on Windows
            with self.tx():
                if self.fts:
                    self.db.execute("""INSERT INTO memory_fts(rowid,norm)
                        SELECT id,norm FROM events WHERE kind IN ('input','say','note','lesson','feedback')
                        AND id NOT IN (SELECT rowid FROM memory_fts)""")
                self.db.execute("delete from superseded")
                for row in self.db.execute("select body from events where kind='revision' order by id"):
                    r = json.loads(row["body"])
                    self.db.execute("insert or replace into superseded values(?,?)",(r["old"],r["new"]))
                self.db.execute(f"pragma application_id={APP}")
                self.db.execute(f"pragma user_version={SCHEMA}")
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def tx(self):
        with self.lock, self.db:
            yield

    def append(self, actor, kind, body):
        if not isinstance(body, str):
            body = dump(body)
        event = self.db.execute("insert into events(ts,actor,kind,body,norm) values(?,?,?,?,?)",
                                (self.clock(), actor, kind, body, key(body))).lastrowid
        if self.fts and kind in MEMORY_KINDS:
            self.db.execute("insert into memory_fts(rowid,norm) values(?,?)",(event,key(body)))
        return event

    def load(self):
        with self.lock:
            row = self.db.execute("select body from events where kind='state' order by id desc limit 1").fetchone()
            if row:
                return json.loads(row[0])
            row = self.db.execute("select payload from checkpoint where id=1").fetchone()
            return json.loads(row[0]) if row else None

    def save(self, state):
        # Snapshot is itself a journal event. The mutable checkpoint is only a projection.
        self.append("system","state",state)
        self.db.execute("insert or replace into checkpoint values(1,?)",(dump(state),))

    def pending(self, cursor):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "select id,ts,actor,body from events where kind='input' and id>? order by id",(cursor,))]

    def event(self, event_id):
        with self.lock:
            r = self.db.execute("select id,ts,actor,kind,body from events where id=?",(event_id,)).fetchone()
            return dict(r) if r else None

    def groups(self, floor=0):
        ceiling=2**63-1
        while True:
            with self.lock:
                rows=self.db.execute(
                    "select id,body from events where kind='exchange' and id>=? and id<? order by id desc limit 32",
                    (floor,ceiling)).fetchall()
            if not rows:
                return
            for r in rows:
                group=json.loads(r["body"])
                group["id"]=r["id"]
                yield group
            ceiling=rows[-1]["id"]

    def search(self, query, cursor, *, limit=5, notes_only=False):
        q = key(query)
        if not notes_only and not q:
            raise ValueError("Empty search")
        kinds = "('note')" if notes_only else "('input','say','note','lesson','feedback')"
        clause = f"e.kind in {kinds} and (e.kind!='input' or e.id<=?) and e.id not in (select old_id from superseded)"
        args = [cursor]
        source = "events e"
        if not notes_only:
            if self.fts and len(q)>=3:
                source += " join memory_fts f on e.id=f.rowid"
                clause += " and memory_fts match ?"
                args.append('"' + q.replace('"','""') + '"')
            else:
                clause += " and instr(e.norm,?)>0"
                args.append(q)
        with self.lock:
            return [dict(r) for r in self.db.execute(
                f"select e.id,e.ts,e.actor,e.kind,e.body from {source} where {clause} order by e.id desc limit ?",
                (*args,limit))]

    def revision(self, old, new):
        self.append("aram","revision",{"old":old,"new":new})
        self.db.execute("insert into superseded values(?,?)",(old,new))

    def lesson_candidates(self):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "select id,body from events where kind='lesson' and id not in (select old_id from superseded) order by id desc limit 100")]

    def close(self):
        with self.lock:
            self.db.close()


class WriterLock:
    """OS-owned lease, released even on process death. No stale PID files."""
    def __init__(self, path):
        self.file = None
        if str(path) == ":memory:":
            return
        file = Path(str(path)+".writer")
        self.file = file.open("a+b")
        try:
            self.file.seek(0)
            if not self.file.read(1):
                self.file.write(b"0")
                self.file.flush()
            self.file.seek(0)
            import os
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            self.file.close()
            raise RuntimeError("Another Aram runtime already owns this DB")

    def close(self):
        if self.file is not None:
            self.file.close()
            self.file = None
