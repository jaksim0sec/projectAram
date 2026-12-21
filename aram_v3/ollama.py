"""Ollama adapter. Native calls, raw stream receipts, measured usage when available."""
from __future__ import annotations

import json
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError

from .protocol import Action, MARK, TIME_SUFFIX, validate
from .context import TOOLS

MODEL = "ssfdre38/gemma4-turbo:e4b"


def post(endpoint,payload):
    req=Request("http://127.0.0.1:11434/api/"+endpoint,
                json.dumps(payload,ensure_ascii=False).encode(),{"Content-Type":"application/json"})
    try:
        with build_opener(ProxyHandler({})).open(req,timeout=300) as response:
            for line in response:
                if line.strip():
                    item=json.loads(line)
                    if "error" in item:
                        raise RuntimeError(item["error"])
                    yield item
    except HTTPError as exc:
        raise RuntimeError(exc.read(2048).decode(errors="replace")) from exc


class Ollama:
    def __init__(self,transport=post,*,model=MODEL,window=8192,threads=6,keep_alive="10m"):
        self.transport,self.model,self.window=transport,model,window
        self.threads,self.keep_alive=threads,keep_alive
        self.reasoning_supported=None
        self.identity={}

    def check(self):
        info=next(iter(self.transport("show",{"model":self.model})))
        caps=info.get("capabilities",[])
        if "tools" not in caps:
            raise RuntimeError(f"{self.model}: native tool support not reported ({caps})")
        self.reasoning_supported="thinking" in caps
        self.identity={"model":self.model,"capabilities":caps,"details":info.get("details",{}),
                       "modified_at":info.get("modified_at")}
        return caps

    def generate(self,plan,*,thinking,record,status):
        payload={"model":self.model,"messages":plan.messages,"tools":TOOLS,
                 "stream":True,"truncate":False,"shift":False,"keep_alive":self.keep_alive,
                 "options":{"num_ctx":self.window,"num_predict":plan.budget,"num_thread":self.threads,
                            "num_gpu":0}}
        if self.reasoning_supported is not False:
            payload["think"]=thinking
        content=""
        thought=[]
        calls=[]
        marker_end=0
        tail=""
        last=None
        # Ollama exposes parsed tool calls rather than a live mutable KV session.
        # After the first call, quarantine subsequent text and drain only for usage.
        # Never execute until the server confirms a complete single call.
        for row in self.transport("chat",payload):
            record(row)
            msg=row.get("message",{})
            if not calls:
                chunk=msg.get("content","")
                content+=chunk
                thought.append(msg.get("thinking",""))
                tail+=chunk
                for m in MARK.finditer(tail):
                    if m.end()>marker_end:
                        status(m[1])
                        marker_end=m.end()
                if len(tail)>400:
                    removed=len(tail)-200
                    tail=tail[removed:]
                    marker_end=max(0,marker_end-removed)
            calls.extend(msg.get("tool_calls",[]))
            if row.get("done"):
                last=row
                break
        if last is None:
            raise RuntimeError("Ollama stream interrupted before completion")
        stats={k:last[k] for k in ("eval_count","prompt_eval_count","prompt_eval_cached_count",
               "eval_duration","prompt_eval_duration","load_duration","total_duration","done_reason") if k in last}
        n=stats.get("eval_count")
        if type(n) is not int or not 1<=n<=plan.budget:
            raise RuntimeError("Missing or invalid measured generation charge")
        matches=MARK.findall(content)
        current=matches[-1] if matches else ""
        clean=TIME_SUFFIX.sub("",MARK.sub("",content).strip())
        try:
            if stats.get("done_reason","stop")!="stop" or len(calls)>1 or "〔지금" in clean:
                raise ValueError("Incomplete output or multiple actions")
            if calls:
                call=calls[0]
                func=call["function"]
                args=validate(func["name"],func["arguments"])
                return Action(func["name"],args,thinking="".join(thought),status=current,stats=stats,call=call)
            if not clean:
                raise ValueError("No complete action")
            return Action("say",text=clean,thinking="".join(thought),status=current,stats=stats)
        except (ValueError,KeyError,TypeError) as exc:
            return Action("invalid",status=current,stats=stats,error=str(exc))
