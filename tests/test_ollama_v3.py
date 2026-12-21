import json
import unittest
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
from unittest.mock import patch
from urllib.request import Request

from aram_v3 import Engine
from aram_v3.ollama import Ollama, MODEL
from aram_v3.context import Context


def tool(name,**args):
    return {"function":{"name":name,"arguments":args}}


def stream(text="",calls=(),reason="stop",thinking=""):
    return [{"message":{"content":text,"thinking":thinking,"tool_calls":list(calls)}},
            {"done":True,"done_reason":reason,"eval_count":7,"prompt_eval_count":1300,"prompt_eval_cached_count":900}]


class Adapter(unittest.TestCase):
    def setUp(self):
        self.sent=[]
        self.rows=[]
        self.events=[]
        def fake(endpoint,payload):
            self.sent.append((endpoint,payload))
            return iter(self.rows)
        self.client=Ollama(fake)
        self.e=Engine(":memory:",model=self.client,continuous=True,notify=self.events.append)
        self.addCleanup(self.e.close)
    def run_rows(self,rows):
        self.rows=rows
        return self.e.advance()
    def test_tool_prefix_and_native_receipt(self):
        self.e.send("기억 기록")
        self.run_rows([{"message":{"thinking":"논점"}}]+stream("가짜 결과",[tool("search_memory",keyword="기억")]))
        self.run_rows(stream("응"))
        first,last=self.sent[-2][1],self.sent[-1][1]
        self.assertEqual(first["messages"],last["messages"][:len(first["messages"])])
        self.assertEqual(first["tools"],last["tools"])
        self.assertFalse(last["truncate"])
        self.assertFalse(last["shift"])
        self.assertEqual(last["messages"][-2]["thinking"],"논점")
        self.assertNotIn("가짜 결과",str(last))
        self.assertEqual(last["messages"][-1]["role"],"tool")
        self.assertIn("기억 기록",last["messages"][-1]["content"])
        self.assertEqual(self.e.command("/stats")["prompt_eval_cached_count"],900)
        self.e.send("새 이야기")
        self.run_rows(stream("응"))
        self.assertNotIn("논점",str(self.sent[-1][1]["messages"]))
    def test_split_status_and_time(self):
        self.run_rows([{"message":{"content":"안녕〔지"}}]+stream("금: 조사 중〕! (12/20 00:30)"))
        self.assertEqual([e["text"] for e in self.events if e["kind"]=="status"],["조사 중"])
        self.assertEqual(self.e.get_status(),"조사 중")
        self.assertEqual(self.e.journal.search("안녕",0)[0]["body"],"안녕!")
    def test_malformed_never_executes(self):
        for rows in [stream(calls=[tool("write_note",content="기록")]*2),
                     stream(calls=[tool("write_note",content="기록")],reason="length"),
                     stream(calls=[tool("write_note",content=3)]),
                     stream(calls=[tool("delete")])]:
            self.e.send("입력")
            self.run_rows(rows)
            self.assertFalse(self.e.journal.search("기록",0))
    def test_stream_failure_and_budget(self):
        self.e.send("입력")
        self.assertEqual(self.run_rows(stream(calls=[tool("write_note",content="기록")])[:-1]),"fault")
        self.assertEqual(self.e.state["cursor"],0)
        self.assertFalse(self.e.journal.search("기록",0))
        self.assertIsNone(self.e.advance())
    def test_large_input_suspends_without_retries(self):
        self.e.send("가"*10000)
        self.assertEqual(self.run_rows([]),"context")
        self.assertFalse(self.sent)
        self.assertIsNone(self.e.advance())
    def test_rollover_preserves_active_input_and_progress(self):
        self.e.context=Context(8192,history=600)
        self.e.send("실제로 지켜야 할 조건")
        self.run_rows(stream(calls=[tool("think_more",progress="근거를 확인하는 중")]))
        for i in range(5):
            self.run_rows(stream(calls=[tool("write_note",content=f"기록 {i} "+"가나다라"*70)]))
        self.assertTrue(self.e.state["floor"]>0)
        self.assertIn("실제로 지켜야 할 조건",str(self.sent[-1][1]["messages"]))
        self.assertIn("근거를 확인하는 중",str(self.sent[-1][1]["messages"]))
        self.assertTrue(self.e.journal.search("실제로",2**63-1))
        for _,payload in self.sent:
            for i,m in enumerate(payload["messages"]):
                if m["role"]=="tool":
                    self.assertIn("tool_calls",payload["messages"][i-1])
    def test_no_rollover_without_working_cue(self):
        self.e.context=Context(8192,history=512)
        self.e.send("조건")
        self.run_rows(stream(calls=[tool("write_note",content="가"*700)]))
        self.run_rows(stream(calls=[tool("write_note",content="나"*700)]))
        self.assertEqual(self.run_rows(stream("답")),"context")
    def test_reasoning_toggle(self):
        self.run_rows(stream(calls=[tool("enable_reasoning")]))
        self.run_rows(stream("응",thinking="검토"))
        self.assertTrue(self.sent[-1][1]["think"])
        self.assertFalse(self.e.state["reasoning"])
    def test_real_loopback_http(self):
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_POST(self):
                received.append((self.path,json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                rows=[{"capabilities":["tools","thinking"]}] if self.path=="/api/show" else stream(calls=[tool("stay_silent")])
                for row in rows:
                    self.wfile.write(json.dumps(row).encode()+b"\n")
        with HTTPServer(("127.0.0.1",0),Handler) as server:
            worker=Thread(target=server.serve_forever,args=(0.01,),daemon=True)
            worker.start()
            try:
                def local(url,*args):
                    return Request(url.replace(":11434",":"+str(server.server_port)),*args)
                with patch("aram_v3.ollama.Request",local):
                    client=Ollama()
                    self.assertIn("tools",client.check())
                    self.e.model=client
                    self.assertEqual(self.e.advance(),"rest")
                self.assertEqual([r[0] for r in received],["/api/show","/api/chat"])
                self.assertEqual(received[-1][1]["model"],MODEL)
            finally:
                server.shutdown()
                worker.join()
