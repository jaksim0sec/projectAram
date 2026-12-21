"""V3 experimental single-owner engine. Each advance is one model boundary."""
import json
import sqlite3
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

SOUL = Path(__file__).with_name("soul.txt").read_text(encoding="utf8").strip()


@dataclass(frozen=True)
class Action:
    name: str
    text: str = ""
    delay: int = 0
    tokens: int = 1
    status: str = ""
    wire: dict | None = None


def key(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


class Engine:
    """One event-loop owner. Model callback may enqueue input while generating."""
    def __init__(self, path, *, clock=time.time, budget=2000, continuous=False):
        if type(budget) is not int or budget < 1:
            raise ValueError("budget")
        self.clock = clock
        self.db = db = sqlite3.connect(path)
        app = db.execute("pragma application_id").fetchone()[0]
        if app != 0x41524D33:
            if app or db.execute("select 1 from sqlite_master").fetchone():
                db.close()
                raise ValueError("requires separate V3 database")
            db.executescript("""
            BEGIN;
            PRAGMA application_id=0x41524D33;
            PRAGMA user_version=1;
            CREATE TABLE events(id INTEGER PRIMARY KEY, ts REAL, actor TEXT,
              kind TEXT, body TEXT, norm TEXT);
            CREATE TABLE delivered(input_id INTEGER PRIMARY KEY, boundary INTEGER);
            CREATE TRIGGER immutable BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'immutable'); END;
            CREATE TRIGGER permanent BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'immutable'); END;
            CREATE TABLE checkpoint(id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT);
            COMMIT;
            """)
        if db.execute("pragma user_version").fetchone()[0] != 1:
            raise ValueError("schema")
        db.execute("create index if not exists note_norm on events(norm) where kind='note'")
        db.execute("create index if not exists event_kind_id on events(kind,id)")
        row = db.execute("select payload from checkpoint").fetchone()
        initial = dict(mode="ready", due=None, left=budget, budget=budget,
                       continuous=continuous, steps=0, seen=[], status="", cursor=0)
        with db:
            state = json.loads(row[0]) if row else initial
            self._log("system", "open", "resume" if row else "sandbox")
            self._save(state)
        self.busy = False

    @property
    def state(self):
        return json.loads(self.db.execute("select payload from checkpoint").fetchone()[0])

    def _save(self, s):
        self.db.execute("insert or replace into checkpoint values(1,?)",
                        (json.dumps(s, ensure_ascii=False),))

    def _log(self, actor, kind, text):
        return self.db.execute("insert into events(ts,actor,kind,body,norm) values(?,?,?,?,?)",
                               (self.clock(), actor, kind, text, key(text))).lastrowid

    def send(self, text, actor="user"):
        if actor not in ("user", "other") or not text.strip():
            raise ValueError("input")
        with self.db:
            self._log(actor, "input", text)

    def command(self, cmd):
        if cmd == "/status":
            return self.state
        if self.busy:
            raise RuntimeError("apply at model boundary")
        s = self.state
        if cmd == "/pause":
            if s["mode"] != "paused":
                s["prior"], s["mode"] = s["mode"], "paused"
        elif cmd == "/resume":
            s["mode"] = s.pop("prior", s["mode"])
        elif cmd == "/refill":
            s.update(left=s["budget"], steps=0)
            if s["mode"] == "budget":
                s["mode"] = "scheduled" if s["due"] is not None else "ready"
        elif cmd in ("/continuous on", "/continuous off"):
            s["continuous"] = cmd.endswith(" on")
        else:
            raise ValueError(cmd)
        with self.db:
            self._log("operator", "config", cmd)
            self._save(s)

    def search(self, query, cursor=9223372036854775807):
        q = key(query)
        if not q:
            raise ValueError("empty query")
        return self.db.execute("""select id,actor,kind,substr(body,1,240) from events
            where kind in ('input','say','note') and (kind!='input' or id<=?) and instr(norm,?)>0
            order by id desc limit 5""", (cursor,q)).fetchall()

    def exchanges(self):
        for (body,) in self.db.execute("select body from events where kind='exchange' order by id desc"):
            yield json.loads(body)

    def advance(self, model):
        if self.busy:
            raise RuntimeError("recursive inference")
        s = self.state
        if s["mode"] == "paused":
            return None
        incoming = self.db.execute("""select id,actor,body from events
            where kind='input' and id>? order by id""", (s["cursor"],)).fetchall()
        if incoming:
            s.update(cursor=incoming[-1][0], mode="ready", left=s["budget"],
                     steps=0, seen=[], due=None)
        elif s["mode"] == "scheduled" and self.clock() >= s["due"]:
            s.update(mode="ready", due=None, steps=0)
        if s["mode"] != "ready":
            return None
        # Pending inputs belong after the previous generation, even if received mid-stream.
        if getattr(model, "uses_exchanges", False):
            history = self.exchanges()
        else:
            history = self.db.execute("""select id,actor,kind,body from (
              select id,actor,kind,body,id as pos from events
              where kind in ('say','result','silent','request')
              union all select id,actor,kind,body,boundary from events
              join delivered on input_id=id)
              order by pos desc,id desc limit 16""").fetchall()[::-1]
            if history and history[0][2] == "result":
                history = history[1:]
        final = not s["continuous"] and s["steps"] >= 2
        self.busy = True
        try:
            a = model(soul=SOUL, history=history, status=s["status"], inputs=incoming,
                      max_tokens=s["left"], terminal_only=final)
        finally:
            self.busy = False
        if not isinstance(a, Action) or type(a.tokens) is not int or not 1 <= a.tokens <= s["left"]:
            raise ValueError("transport contract")
        with self.db:
            for idx, _, _ in incoming:
                boundary = self._log("system", "delivery", str(idx))
                self.db.execute("insert into delivered values(?,?)", (idx,boundary))
            s["left"] -= a.tokens
            s["steps"] += 1
            self._log("aram", "action" if a.name in ("say","silent") else "request", json.dumps({k:v for k,v in vars(a).items() if k!="wire"}, ensure_ascii=False))
            if a.status:
                s["status"] = a.status
                self._log("aram", "status", a.status)
            name, body = a.name, a.text
            sig = [name, key(body)]
            invalid = (name not in {"say","silent","search","note","continue","defer"}
                       or (name in {"say","search","note"} and not sig[1])
                       or (name == "defer" and (type(a.delay) is not int or not 1 <= a.delay <= 86400))
                       or (final and name not in ("say","silent")))
            if invalid:
                s["mode"] = "invalid"
                self._log("system", "flag", "invalid action")
            elif name in ("say", "silent"):
                self._log("aram", name, body if name == "say" else "")
                s["mode"] = "rest"
            elif sig in s["seen"] or (name=="note" and self.db.execute(
                    "select 1 from events where kind='note' and norm=? limit 1",
                    (sig[1],)).fetchone()):
                s["mode"] = "repeat"
                self._log("system", "flag", "repeat")
            else:
                s["seen"] = (s["seen"] + [sig])[-16:]
                if name == "search":
                    self._log("tool", "result", json.dumps(self.search(body,s["cursor"]), ensure_ascii=False))
                elif name == "note":
                    idx = self._log("aram", "note", body)
                    self._log("tool", "result", str(idx))
                    s["seen"] = [x for x in s["seen"] if x[0] != "search" or x[1] not in sig[1]]
                else:
                    if body:
                        s["status"] = body
                    if name == "defer":
                        s.update(mode="scheduled", due=self.clock()+a.delay)
            if a.wire is not None:
                wire = a.wire
                msgs = wire["messages"]
                if s["mode"] == "repeat":
                    msgs.pop()  # never replay a rejected tool call
                if s["mode"] not in ("repeat", "invalid") and msgs[-1].get("tool_calls"):
                    fn = msgs[-1]["tool_calls"][0]["function"]["name"]
                    result = "ok"
                    if name in ("search", "note"):
                        result = self.db.execute("select body from events where kind='result' order by id desc limit 1").fetchone()[0]
                    msgs.append(dict(role="tool", tool_name=fn, content=result))
                wire.update(mode=s["mode"], status=s["status"])
                self._log("system","exchange",json.dumps(wire,ensure_ascii=False))
            if not s["left"] and s["mode"] in ("ready","scheduled"):
                s["mode"] = "budget"
            self._save(s)
        return s["mode"]

    def drive(self, model, wait):
        """wait(timeout_seconds_or_None) pumps external events, returns False on shutdown."""
        while True:
            if self.advance(model) is not None:
                if not wait(0):
                    return
                continue
            s = self.state
            timeout = max(0, s["due"]-self.clock()) if s["mode"] == "scheduled" else None
            if not wait(timeout):
                return


def fit_history(context, render_tokens, window):
    """Measure actual template including tools. Never silently truncate current input."""
    history = context["history"]
    room = window - context["max_tokens"]
    def render(start):
        return render_tokens(**dict(context, history=history[start:]))
    tokens = render(0)
    if len(tokens) <= room:
        return tokens
    # Remove oldest groups only. Never detach a tool result from its request.
    for i in range(4, len(history), 4):
        if history[i][2] == "result":
            continue
        tokens = render(i)
        if len(tokens) <= room:
            return tokens
    raise OverflowError("preserve active context and suspend before inference")
