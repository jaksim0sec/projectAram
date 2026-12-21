"""Local Ollama transport. No cloud fallback, pulls or inference probes."""
import json
import re
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError

from . import Action

MODEL = "ssfdre38/gemma4-turbo:e4b"
MARK = re.compile(r"〔지금[:：]\s*([^〔〕\n]{1,180})〕")
SPEC = {
    "stay_silent": ("silent", "대답 없이 이번 활동을 끝낸다.", {}),
    "search_memory": ("search", "노트와 대화 원문을 찾는다.", {"keyword":"string"}),
    "write_note": ("note", "기억할 내용을 노트에 남긴다.", {"content":"string"}),
    "think_more": ("continue", "지금 이어갈 미결 사항을 남기고 계속한다.", {"progress":"string"}),
    "defer": ("defer", "미결 사항을 남기고 지정한 초 뒤 재개한다.",
              {"progress":"string", "seconds":"integer"}),
}


def tools(final):
    return [dict(type="function", function=dict(name=n, description=d, parameters=dict(
        type="object", properties={k:dict(type=v) for k,v in fields.items()},
        required=list(fields), additionalProperties=False)))
        for n,(kind,d,fields) in SPEC.items() if not final or kind=="silent"]


def post(endpoint, payload):
    req = Request("http://127.0.0.1:11434/api/"+endpoint,
                  json.dumps(payload, ensure_ascii=False).encode(),
                  {"Content-Type":"application/json"})
    try:
        with build_opener(ProxyHandler({})).open(req, timeout=300) as response:
            for line in response:
                if line.strip():
                    item = json.loads(line)
                    if "error" in item:
                        raise RuntimeError(item["error"])
                    yield item
    except HTTPError as e:
        raise RuntimeError(e.read(2048).decode(errors="replace")) from e


def decode(call):
    fn = call["function"]
    name, args = fn["name"], fn["arguments"]
    kind, _, fields = SPEC[name]
    if not isinstance(args,dict) or args.keys()!=fields.keys():
        raise ValueError("tool arguments")
    for k,typ in fields.items():
        if typ=="string" and (not isinstance(args[k],str) or not args[k].strip()):
            raise ValueError(k)
        if typ=="integer" and (type(args[k]) is not int or not 1<=args[k]<=86400):
            raise ValueError(k)
    return kind, next((v for v in args.values() if isinstance(v,str)), ""), args.get("seconds",0)


def size(obj):
    # Conservative proxy, not Ollama's private rendered chat template.
    return len(json.dumps(obj, ensure_ascii=False).encode())


class Ollama:
    uses_exchanges = True
    def __init__(self, transport=post, *, think=False, window=16384, notify=lambda s: None):
        self.transport, self.think, self.window, self.notify = transport, think, window, notify

    def check(self):
        data = next(iter(self.transport("show", {"model":MODEL})))
        caps = data.get("capabilities", [])
        if "tools" not in caps or (self.think and "thinking" not in caps):
            raise RuntimeError(f"{MODEL} capabilities={caps}. 도구 또는 추론 지원을 확인할 수 없음")
        if "thinking" not in caps:
            self.think = None
        return caps

    def __call__(self, *, soul, history, status, inputs, max_tokens, terminal_only):
        schema = tools(terminal_only)
        fixed = [{"role":"system","content":soul}]
        extra = [{"role":"user","content":f"[{actor}] {body}"} for _,actor,body in inputs]
        # history contains complete exchanges, newest first, fetched lazily.
        groups = []
        used = size(fixed)+size(schema)+size(extra)+max_tokens+768
        if used > self.window:
            raise OverflowError("현재 입력이 컨텍스트 예산을 초과함")
        continuing = not inputs
        used += size(status)+32*len(extra)
        for group in history:
            if not groups and group["mode"] in ("scheduled","rest","repeat","invalid"):
                continuing = False
            if not continuing:
                for msg in group["messages"]:
                    msg.pop("thinking",None)
            cost = size(group["messages"])+32*len(group["messages"])
            if used+cost > self.window:
                if not groups or continuing:
                    raise OverflowError("진행 중인 작업을 자를 수 없음")
                break
            groups.append(group)
            used += cost
            if group["start"]:
                continuing = False
        if not extra and (not groups or groups[0]["mode"]=="scheduled"):
            extra.append(dict(role="user",content="[system] "+("예약 시각 도달" if groups else "켜짐")))
        if status and not any(status in json.dumps(g["messages"],ensure_ascii=False) for g in groups):
            extra.insert(0,dict(role="user",content="[system] 마지막 상태 "+status))
        messages = fixed+[m for g in reversed(groups) for m in g["messages"]]+extra
        payload = dict(model=MODEL, messages=messages, tools=schema, stream=True,
                       options=dict(num_ctx=self.window,num_predict=max_tokens),keep_alive="10m")
        if self.think is not None:
            payload["think"] = self.think
        content, thought, calls, last = "", [], [], None
        marker_tail = ""
        for row in self.transport("chat",payload):
            msg = row.get("message",{})
            content += msg.get("content","")
            thought.append(msg.get("thinking",""))
            calls.extend(msg.get("tool_calls",[]))
            chunk = msg.get("content","")
            marker_tail += chunk
            for marker in MARK.finditer(marker_tail):
                if marker.end()>len(marker_tail)-len(chunk):
                    self.notify(marker[1])
            marker_tail = marker_tail[-200:]
            if row.get("done"):
                last = row
                break
        if last is None or type(last.get("eval_count")) is not int:
            raise RuntimeError("incomplete Ollama stream")
        count = last["eval_count"]
        if not 1<=count<=max_tokens:
            raise RuntimeError("unexpected eval_count")
        stats = {k:last[k] for k in ("eval_count","prompt_eval_count","eval_duration",
                 "prompt_eval_duration","done_reason") if k in last}
        raw = dict(content=content, thinking="".join(thought), tool_calls=calls)
        clean = MARK.sub("",content).strip()
        statuses = MARK.findall(content)
        wire = dict(messages=extra, start=bool(extra), stats=stats, model=MODEL, raw=raw)
        try:
            if last.get("done_reason","stop")!="stop" or len(calls)>1 or "〔지금" in clean:
                raise ValueError("incomplete or multiple actions")
            if calls:
                kind, text, delay = decode(calls[0])
                if terminal_only and kind!="silent":
                    raise ValueError("terminal only")
            elif clean:
                kind, text, delay = "say", clean, 0
            else:
                raise ValueError("empty response")
        except (KeyError,TypeError,ValueError):
            return Action("invalid",tokens=count,wire=wire)
        assistant = dict(role="assistant",content=content if not calls else "")
        if calls:
            assistant["tool_calls"] = calls
        if raw["thinking"]:
            assistant["thinking"] = raw["thinking"]
        wire["messages"].append(assistant)
        return Action(kind,text,delay,count,statuses[-1] if statuses else "",wire)
