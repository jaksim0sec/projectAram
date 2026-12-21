"""Bounded transcript with stable prefixes and explicit loss of working context."""
from __future__ import annotations

from dataclasses import dataclass
import json
import math
import re
import unicodedata

from .protocol import schemas
from .store import dump, stamp, key

TOOLS = schemas()


def grams(text):
    text = re.sub(r"[^\w]+","",key(text))
    return {text[i:i+3] for i in range(max(0,len(text)-2))}


def similarity(a,b):
    if key(a)==key(b):
        return 1.0
    x,y = grams(a),grams(b)
    return len(x&y)/len(x|y) if x and y else 0.0


def units(text):
    """Initial estimate in token-like units, deliberately independent of JSON bytes."""
    latin = 0
    other = 0
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch.isspace()):
            latin += 1
        elif unicodedata.category(ch).startswith("L"):
            other += 1.35
        else:
            other += 1
    return math.ceil(latin/3+other)


def estimate(messages):
    return 32 + sum(10+units(dump(m)) for m in messages) + units(dump(TOOLS))


def snapshot(state):
    return {"slots":list(state["slots"]), "status":state["status"],
            "progress":state["progress"], "deferred":list(state["deferred"]),"active_inputs":list(state.get("active_inputs",[])),"chain":state["chain"]}


def system_text(soul, anchor):
    # Anchor changes only when the retained transcript is rebased.
    return (soul + "\n\n어떤 상황에서도 기억해야 하는 것만. 나머지는 노트로.\n"+
            "\n".join(f"{i+1}. {slot}" for i,slot in enumerate(anchor["slots"]))+
            "\n마지막 상태: "+(anchor["status"] or "(없음)")+
            "\n이어가던 사항: "+(anchor["progress"] or "(없음)")+
            ("\n예약된 미결 사항: "+dump(anchor["deferred"]) if anchor["deferred"] else ""))


def external(actor, text, ts):
    return {"role":"user","content":f"[{actor}] {text} ({stamp(ts)})"}


@dataclass
class Plan:
    messages: list
    prefix: list
    floor: int
    anchor: dict
    estimated: int
    budget: int
    rebased: bool
    recalled: list


class Context:
    def __init__(self, window=8192, history=3500):
        if window<4096 or history<512:
            raise ValueError("Context budget too small")
        self.window,self.history = window,history

    def make(self, journal, state, soul, incoming, runtime_events, allowed):
        # No new classifier, summary call or per-step persona rewrite.
        prefix = [external(r["actor"],r["body"],r["ts"]) for r in incoming]
        query = " ".join(r["body"] for r in incoming)
        recalled=[]
        if query and state.get("experience",True):
            candidates=[]
            for row in journal.lesson_candidates():
                item=json.loads(row["body"])
                condition=item["when"]
                score = 1.0 if key(condition) in key(query) else similarity(condition,query)
                if score>=0.28:
                    candidates.append((score,row["id"],item))
            for _,ident,item in sorted(candidates,reverse=True)[:2]:
                recalled.append(ident)
                # Model-origin hypothesis with explicit source; no authority escalation.
                prefix.append(external("system",f"내가 적은 잠정 교훈 #{ident} (근거 #{item['source']}): {item['lesson']}",journal.clock()))
        prefix += [external("system",text,journal.clock()) for text in runtime_events]
        initial_anchor = state.get("anchor") or snapshot(state)
        groups = list(journal.groups(state.get("floor",0)))
        # Legacy exchanges remain in the raw journal and searchable memory, but
        # must not be interpreted as complete v2 wire exchanges.
        groups=[g for g in reversed(groups) if g.get("format")==2]
        floor = state.get("floor",0)
        anchor=initial_anchor
        old_floor=floor
        # Keep exact tool-request/result pairs indivisible. Drop completed
        # exchanges in batches; protect the newest exchange of an active chain.
        def render():
            messages=[{"role":"system","content":system_text(soul,anchor)}]
            if anchor.get("chain")==state["chain"]:
                for item in anchor.get("active_inputs",[]):
                    messages.append({"role":"user","content":f"[{item['actor']} · 이어지는 입력 #{item['id']}] {item['text']} ({item['time']})"})
            for group in groups:
                for original in group["messages"]:
                    m=dict(original)
                    if not state["keep_think"] and (group["chain"]!=state["chain"] or not state["active"]):
                        m.pop("thinking",None)
                    messages.append(m)
            return messages+prefix
        scale=max(1.0,state.get("token_scale",1.0))
        capacity=self.window-allowed-384
        while True:
            messages=render()
            cost=math.ceil(estimate(messages)*scale)
            history_cost=sum(10+units(dump(m)) for m in messages[1:len(messages)-len(prefix) if prefix else len(messages)])
            if cost<=capacity and (history_cost*scale<=self.history or len(groups)<=1):
                return Plan(messages,prefix,floor,anchor,cost,allowed,floor!=old_floor,recalled)
            if not groups:
                raise OverflowError("Current input or pinned memory cannot fit in the context")
            if len(groups)==1 and state["active"] and groups[-1]["chain"]==state["chain"]:
                # Never silently excise an unresolved tool result.
                raise OverflowError("Latest unresolved exchange exceeds the context")
            # If rolling a long active chain, require a model-authored carry
            # (status alone is not treated as a reliable summary).
            drop=min(5,max(1,len(groups)-1))
            dropping=groups[:drop]
            if state["active"] and any(g["chain"]==state["chain"] for g in dropping) and not state["progress"]:
                raise OverflowError("Active reasoning has no saved continuation")
            groups=groups[drop:]
            floor=dropping[-1]["id"]+1
            anchor=groups[0]["before"] if groups else snapshot(state)
            # For active trimming, carry current progress explicitly without
            # modifying the archived exchanges.
            if state["active"] and state["progress"]:
                anchor={**anchor,"progress":state["progress"],"active_inputs":state.get("active_inputs",[]),"chain":state["chain"]}
