import json
import unittest
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
from unittest.mock import patch
from urllib.request import Request

from aram_v3 import Engine
from aram_v3.ollama import Ollama, MODEL


def tool(name, **args):
    return {"function":{"name":name,"arguments":args}}


def stream(text="", calls=(), reason="stop"):
    return [{"message":{"content":text,"tool_calls":calls}},
            {"done":True,"done_reason":reason,"eval_count":7,"prompt_eval_count":102}]


class Adapter(unittest.TestCase):
    def setUp(self):
        self.e = Engine(":memory:",continuous=True)
        self.addCleanup(self.e.db.close)
        self.sent = []
        self.status = []
        def fake(endpoint, payload):
            self.sent.append(payload)
            return iter(self.rows)
        self.client = Ollama(fake,notify=self.status.append)

    def run_rows(self, rows):
        self.rows = rows
        return self.e.advance(self.client)

    def test_tool_boundary(self):
        self.e.send("아람의 기록")
        self.run_rows([{"message":{"thinking":"작업"}}]+stream("가짜 결과", [tool("search_memory",keyword="아람")]))
        self.run_rows(stream("답"))
        sent = self.sent[-1]
        self.assertEqual(sent["options"]["num_predict"],1993)
        self.assertEqual(sent["messages"][:2], self.sent[0]["messages"])
        self.assertEqual(sent["messages"][-2]["thinking"],"작업")
        self.assertNotIn("가짜 결과",str(sent))
        self.assertEqual(sent["messages"][-1]["role"],"tool")
        self.assertIn("아람의 기록",sent["messages"][-1]["content"])
        self.e.send("다음")
        self.run_rows(stream("응"))
        self.assertNotIn("작업",str(self.sent[-1]["messages"][1:]))

    def test_split(self):
        self.run_rows([{"message":{"content":"안녕〔지"}}]+stream("금: 조사 중〕!"))
        self.assertEqual(self.status,["조사 중"])
        self.assertEqual(self.e.state["status"],"조사 중")
        self.assertEqual(self.e.search("안녕")[0][-1],"안녕!")

    def test_bad(self):
        note = tool("write_note",content="기록")
        for rows in [stream(calls=[note,note]), stream(calls=[note],reason="length"),
                     stream(calls=[tool("write_note",content=3)]),
                     stream(calls=[tool("delete")])]:
            self.e.send("입력")
            self.assertEqual(self.run_rows(rows),"invalid")
            self.assertFalse(self.e.search("기록"))

    def test_incomplete(self):
        self.e.send("입력")
        with self.assertRaises(RuntimeError):
            self.run_rows(stream(calls=[tool("write_note",content="기록")])[:-1])
        self.assertFalse(self.e.search("기록"))
        self.assertEqual(self.e.state["cursor"],0)

    def test_budget(self):
        self.e.send("가"*10000)
        with self.assertRaises(OverflowError):
            self.run_rows([])
        self.assertFalse(self.sent)

    def test_http(self):
        received = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_POST(self):
                received.append((self.path,json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                rows = [{"capabilities":["tools"]}] if self.path=="/api/show" else stream(calls=[tool("stay_silent")])
                for row in rows:
                    self.wfile.write(json.dumps(row).encode()+b"\n")
        with HTTPServer(("127.0.0.1",0), Handler) as server:
            thread = Thread(target=server.serve_forever, args=(0.01,),daemon=True)
            thread.start()
            try:
                def local(url,*args):
                    return Request(url.replace(":11434",":"+str(server.server_port)),*args)
                with patch("aram_v3.ollama.Request",local):
                    client = Ollama()
                    self.assertEqual(client.check(),["tools"])
                    self.assertEqual(self.e.advance(client),"rest")
                self.assertEqual([p for p,_ in received],["/api/show","/api/chat"])
                self.assertEqual(received[-1][1]["model"],MODEL)
            finally:
                server.shutdown()
                thread.join()

    def test_capability_no_generation(self):
        self.rows = [{"capabilities":["completion"]}]
        with self.assertRaises(RuntimeError):
            self.client.check()
        self.assertEqual(self.sent,[{"model":MODEL}])

    def test_terminal(self):
        self.e.command("/continuous off")
        self.run_rows(stream(calls=[tool("think_more",progress="A")]))
        self.run_rows(stream(calls=[tool("think_more",progress="B")]))
        self.assertEqual(self.run_rows(stream(calls=[tool("write_note",content="X")])),"invalid")
        self.assertEqual([t["function"]["name"] for t in self.sent[-1]["tools"]],["stay_silent"])
        self.assertFalse(self.e.search("X"))

    def test_note_replay(self):
        rows = stream(calls=[tool("write_note",content="중복 노트")])
        self.run_rows(rows)
        self.e.send("새 입력")
        self.assertEqual(self.run_rows(rows),"repeat")
        self.assertEqual(len(self.e.search("중복 노트")),1)

    def test_restart(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.db"
            self.e = Engine(path,continuous=True)
            self.e.send("근거")
            self.run_rows(stream(calls=[tool("search_memory",keyword="근거")]))
            self.e.db.close()
            self.e = Engine(path)
            try:
                self.run_rows(stream("응"))
                messages = self.sent[-1]["messages"]
                self.assertEqual([m["role"] for m in messages],["system","user","assistant","tool"])
                self.assertIn("근거",messages[-1]["content"])
            finally:
                self.e.db.close()
