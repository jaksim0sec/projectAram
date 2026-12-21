"""Single-model cognitive runtime. Journal is the source of truth, never the cache."""
from __future__ import annotations

import json
import time
from pathlib import Path

from .context import Context, snapshot, similarity
from .protocol import Action, validate
from .store import Journal, WriterLock, dump, key, stamp

SOUL = Path(__file__).with_name("soul.txt").read_text(encoding="utf8").strip()
VERSION="3.2"


class Engine:
    def __init__(self,path,*,model=None,clock=time.time,budget=2000,continuous=False,
                 window=8192,history=3500,step_tokens=512,keep_think=False,notify=None):
        if not 64<=budget<=50000 or not 64<=step_tokens<=4096:
            raise ValueError("Invalid generation budget")
        self.clock=clock
        self.model=model
        self.notify=notify or (lambda event:None)
        self.context=Context(window,history)
        self.step_tokens=step_tokens
        self.lease=WriterLock(path)
        try:
            self.journal=Journal(path,clock)
            self.db=self.journal.db
            self.busy=False
            self._live_status=None
            self.closed=False
            self._boot(budget,continuous,keep_think)
        except BaseException:
            if hasattr(self,"journal"):
                self.journal.close()
            self.lease.close()
            raise

    @property
    def state(self):
        return self.journal.load()

    def _boot(self,budget,continuous,keep_think):
        j=self.journal
        with j.tx():
            prior=j.load()
            state={"mode":"ready","due":None,"left":budget,"budget":budget,
                   "continuous":continuous,"steps":0,"status":"","cursor":0,
                   "slots":[""]*5,"progress":"","deferred":[],"chain":0,"active":False,
                   "reasoning":False,"keep_think":keep_think,"experience":True,
                   "floor":0,"anchor":None,"seen":[],"strikes":0,"token_scale":1.0,
                   "inflight":None,"active_inputs":[],"signals":[],"session":None,"last_input_ts":None}
            if prior:
                state.update(prior)
                if "slots" not in prior:  # v1 migration: preserve old rows and resume cues
                    state.update(progress=prior.get("status",""),seen=[],anchor=None,
                                 chain=0,active=False)
                    if prior.get("due") is not None:
                        state["deferred"]=[{"due":prior["due"],"progress":state["progress"]}]
                    j.append("system","migration",{"from":1,"legacy_checkpoint":prior})
                    # Import only the trustworthy recent wire prefix. Keep every
                    # legacy raw row unchanged; do not invent missing receipts.
                    legacy=list(reversed(list(j.groups())[:30]))
                    for group in legacy:
                        messages=[]
                        for msg in group.get("messages",[]):
                            if msg.get("role") in ("user","assistant","tool"):
                                messages.append(dict(msg))
                        valid=[]
                        i=0
                        while i<len(messages):
                            msg=messages[i]
                            if msg.get("tool_calls"):
                                if (i+1<len(messages) and messages[i+1].get("role")=="tool" and
                                    len(msg["tool_calls"])==1):
                                    valid.extend(messages[i:i+2])
                                    i+=2
                                    continue
                            elif msg["role"]!="tool":
                                valid.append(msg)
                            i+=1
                        if valid:
                            j.append("system","exchange",{"format":2,"chain":-1,"before":snapshot(state),
                                "messages":valid,"mode":group.get("mode","rest"),"stats":group.get("stats",{}),
                                "legacy_event":group["id"]})

            last_session=state.get("session")
            last_sleep=self.db.execute("select ts from events where kind='sleep' order by id desc limit 1").fetchone()
            last_event=self.db.execute("select ts,kind from events order by id desc limit 1").fetchone()
            clean=last_session and self.db.execute(
                "select 1 from events where kind='sleep' and body=?",(str(last_session),)).fetchone()
            gap=max(0,int(self.clock()-(last_sleep[0] if clean and last_sleep else last_event[0] if last_event else self.clock())))
            interrupted=bool(prior and not clean)
            if state.get("inflight"):
                # Charge the reserved allowance; actual consumption is unknown.
                j.append("system","flag",{"failure":"interrupted_generation","attempt":state["inflight"]})
                latest=self.db.execute("select body from events where kind='status' and id>? order by id desc limit 1",
                                       (state["inflight"],)).fetchone()
                if latest:
                    state["status"]=latest[0]
                state.update(inflight=None,mode="fault")
            identity=getattr(self.model,"identity",{}) or {"model":getattr(self.model,"model","unbound")}
            soul_id=self.db.execute("select id from events where kind='soul' and body=? order by id desc limit 1",(SOUL,)).fetchone()
            if not soul_id:
                soul_id=(j.append("operator","soul",SOUL),)
            if state.get("identity")!=identity:
                state["token_scale"]=1.0
            state["identity"]=identity
            state["session"]=j.append("system","boot",{"identity":identity,"runtime":VERSION,
                    "soul":soul_id[0],"config":{"window":self.context.window,"history":self.context.history,
                    "step_tokens":self.step_tokens,"budget":state["budget"],"continuous":state["continuous"],
                    "keep_think":state["keep_think"],"experience":state["experience"]}})
            state["signals"].append(f"켜짐 · 꺼져 있던 시간 {gap}초 · 마지막 상태 {state['status'] or '없음'}"+
                                    (" · 갑자기 꺼졌었음" if interrupted else ""))
            # Explicit process start grants a fresh episode only if settled.
            # Keep resource/operator suspensions and stored reservations intact.
            if state["mode"]=="rest":
                state.update(mode="ready",left=state["budget"],active=False,steps=0)
            if state["mode"]=="scheduled" and state["left"]:
                state.update(mode="ready",active=False,steps=0)
            j.save(state)

    def send(self,content,sender="user"):
        if self.closed:
            raise RuntimeError("Runtime already closed")
        if sender not in ("user","other") or not isinstance(content,str) or not content.strip():
            raise ValueError("Invalid external input")
        with self.journal.tx():
            return self.journal.append(sender,"input",content)

    def get_status(self):
        return self._live_status or self.state["status"] or None

    def command(self,cmd):
        if cmd=="/status":
            return self.state
        if cmd=="/stats":
            return next((g.get("stats",{}) for g in self.journal.groups() if g.get("format")==2),{})
        if cmd=="/context":
            g=next((g for g in self.journal.groups() if g.get("format")==2),{})
            return {"floor":self.state["floor"],"estimated_prompt":g.get("estimated"),
                    "actual_prompt":g.get("stats",{}).get("prompt_eval_count"),"rebased":g.get("rebased"),
                    "cache_tokens":g.get("stats",{}).get("prompt_eval_cached_count")}
        if cmd=="/slots":
            return self.state["slots"]
        if cmd=="/threads":
            return {"current":self.state["progress"],"deferred":self.state["deferred"]}
        if cmd=="/notes" or cmd.startswith("/memory "):
            q=cmd[len("/memory "):] if cmd!="/notes" else ""
            return [self._preview(r) for r in self.journal.search(q,2**63-1,notes_only=cmd=="/notes")]
        if self.busy:
            raise RuntimeError("Configuration changes apply at a generation boundary")
        j=self.journal
        with j.tx():
            s=j.load()
            if cmd=="/pause":
                if s["mode"]!="paused":
                    s.update(prior=s["mode"],mode="paused")
            elif cmd=="/resume":
                if s["mode"]=="paused":
                    s["mode"]=s.pop("prior","ready")
                elif s["mode"] in ("fault","repeat","invalid","context"):
                    s.update(mode="ready",strikes=0)
            elif cmd=="/refill":
                s.update(left=s["budget"],steps=0,strikes=0,seen=[])
                if s["mode"]=="budget":
                    s["mode"]="ready" if s["active"] else ("scheduled" if s["deferred"] else "ready")
                elif s["mode"]=="paused" and s.get("prior")=="budget":
                    s["prior"]="ready"
            elif cmd in ("/continuous on","/continuous off"):
                s["continuous"]=cmd.endswith(" on")
            elif cmd in ("/keep_think on","/keep_think off"):
                s["keep_think"]=cmd.endswith(" on")
            elif cmd in ("/reasoning on","/reasoning off"):
                if cmd.endswith(" on") and getattr(self.model,"reasoning_supported",None) is False:
                    raise ValueError("Model does not support thinking")
                s["reasoning"]=cmd.endswith(" on")
            elif cmd in ("/experience on","/experience off"):
                s["experience"]=cmd.endswith(" on")
            elif cmd.startswith("/budget "):
                n=int(cmd.split()[1])
                if not 64<=n<=50000:
                    raise ValueError("Budget range 64..50000")
                s["left"]=max(0,n-(s["budget"]-s["left"]))
                s["budget"]=n
            elif cmd.startswith("/feedback "):
                content=cmd[len("/feedback "):].strip()
                if not content:
                    raise ValueError("Feedback must contain text")
                event=j.append("user","feedback",content)
                s["signals"].append(f"외부 피드백 #{event}: {content}")
                if s["mode"] in ("rest","scheduled"):
                    s["mode"]="ready"
                j.append("operator","config",{"command":"feedback","event":event})
                j.save(s)
                return event
            else:
                raise ValueError(cmd)
            j.append("operator","config",cmd)
            j.save(s)
            return s["mode"]

    @staticmethod
    def _preview(record,offset=0,length=360):
        text=record["body"]
        return {"id":record["id"],"actor":record["actor"],"kind":record["kind"],
                "time":stamp(record["ts"]),"text":text[offset:offset+length],
                "next_offset":offset+length if len(text)>offset+length else None}

    def _repeat(self,s,name,signature):
        # Evidence-sensitive, whole-episode guard with lexical near-duplicates.
        # No claims of semantic equivalence; imperceptible paraphrases still need the hard budget.
        matches=[item for item in s["seen"] if item[0]==name]
        match=any(key(signature)==key(item[1]) or
                  (len(signature)>=12 and similarity(signature,item[1])>=0.84) for item in matches)
        if not match:
            s["seen"].append([name,signature])
        return match

    def _action(self,s,a):
        j=self.journal
        name=a.name
        arg=validate(name,a.args)
        if not s["continuous"] and s["steps"]>=3 and name!="stay_silent":
            raise ValueError("이제 말하거나 그만둘 차례")
        if name=="stay_silent":
            s.update(active=False,mode="scheduled" if s["deferred"] else "rest",reasoning=False,active_inputs=[])
            j.append("aram","silent","")
            return {"ok":True}
        if name=="search_memory" or name=="recent_notes":
            rows=j.search(arg.get("keyword",""),s["cursor"],notes_only=name=="recent_notes")
            sig=dump([r["id"] for r in rows]) if rows else "empty:"+key(arg.get("keyword","recent"))
            # Equivalent result sets are repeated even under a paraphrased query.
            if self._repeat(s,"lookup",sig):
                raise ValueError("동일한 검색 결과에 새 정보가 없음")
            return {"records":[self._preview(r) for r in rows]}
        if name=="read_memory":
            row=j.event(arg["id"])
            if not row or row["kind"] not in ("input","say","note","lesson","feedback","flag","result") or (
                    row["kind"]=="input" and row["id"]>s["cursor"]):
                raise ValueError("읽을 수 없는 기록")
            if arg["offset"]>len(row["body"]) or self._repeat(s,name,dump(arg)):
                raise ValueError("같은 위치를 이미 읽었거나 범위 초과")
            return self._preview(row,arg["offset"],1000)
        if name in ("write_note","revise_note"):
            content=arg["content"].strip()
            row=self.db.execute("select id from events where kind='note' and norm=? and id not in (select old_id from superseded) limit 1",(key(content),)).fetchone()
            if row:
                raise ValueError(f"같은 노트 #{row[0]}가 이미 있음")
            if name=="revise_note":
                old=j.event(arg["id"])
                if not old or old["kind"]!="note" or self.db.execute("select 1 from superseded where old_id=?",(arg["id"],)).fetchone():
                    raise ValueError("정정 가능한 활성 노트가 아님")
            ident=j.append("aram","note",content)
            if name=="revise_note":
                j.revision(arg["id"],ident)
            return {"id":ident,"replaces":arg.get("id")}
        if name=="edit_slot":
            i=arg["slot"]-1
            old=s["slots"][i]
            if key(old)==key(arg["content"]):
                raise ValueError("슬롯에 변화 없음")
            if self._repeat(s,name,dump([i,arg["content"]])):
                raise ValueError("같은 슬롯 값 반복")
            s["slots"][i]=arg["content"]
            ident=j.append("aram","slot",{"slot":i+1,"old":old,"new":arg["content"],"reason":arg["reason"]})
            return {"id":ident,"slots":s["slots"]}
        if name=="enable_reasoning":
            if s["reasoning"] or getattr(self.model,"reasoning_supported",None) is False:
                raise ValueError("thinking을 이미 사용 중이거나 모델 미지원")
            s["reasoning"]=True
            return {"thinking":True}
        if name in ("think_more","defer"):
            progress=arg.get("progress","")
            if self._repeat(s,name,progress or (a.thinking[-800:] if a.thinking else "")):
                raise ValueError("새 진행 단서가 없는 반복")
            if progress:
                s["progress"]=progress
                j.append("aram","progress",progress)
            if name=="defer":
                if len(s["deferred"])>=8:
                    raise ValueError("예약된 미결 사항 한도")
                ident=j.append("aram","deferred",{"progress":progress,"due":self.clock()+arg["seconds"]})
                s["deferred"].append({"id":ident,"progress":progress,"due":self.clock()+arg["seconds"]})
                s.update(mode="scheduled",active=False,reasoning=False,active_inputs=[])
                return {"id":ident,"due":stamp(s["deferred"][-1]["due"])}
            return {"ok":True}
        if name=="learn_from":
            source=j.event(arg["id"])
            if not source or source["kind"] not in ("flag","feedback","result"):
                raise ValueError("실제 결과, 실패 또는 외부 피드백 ID 필요")
            item={"source":source["id"],"when":arg["when"],"lesson":arg["lesson"]}
            replace=arg.get("replace")
            if replace:
                old=j.event(replace)
                if not old or old["kind"]!="lesson" or self.db.execute(
                        "select 1 from superseded where old_id=?",(replace,)).fetchone():
                    raise ValueError("정정 가능한 교훈이 아님")
                if json.loads(old["body"])["source"]==source["id"]:
                    raise ValueError("교훈 정정에는 별도의 결과 또는 피드백이 필요함")
            if any(r["id"]!=replace and similarity(json.loads(r["body"])["lesson"],arg["lesson"])>=0.84
                   for r in j.lesson_candidates()):
                raise ValueError("유사한 교훈이 이미 있음")
            ident=j.append("aram","lesson",item)
            if replace:
                j.revision(replace,ident)
            return {"id":ident,"source":source["id"],"replaces":replace,"status":"잠정 교훈"}
        raise ValueError("Unknown action")

    def advance(self,model=None):
        if self.busy or self.closed:
            raise RuntimeError("Runtime unavailable")
        if model is not None:
            self.model=model
        if self.model is None:
            raise RuntimeError("Model not configured")
        j=self.journal
        s=j.load()
        if s["mode"] in ("paused","fault","context","budget"):
            return None
        incoming=j.pending(s["cursor"])
        events=list(s["signals"])
        if incoming:
            # A new external event permits new work, but does not erase the
            # active thought, deferred threads, or the last committed receipt.
            s["mode"]="ready"
            if not s["active"]:
                s.update(left=s["budget"],seen=[],steps=0,strikes=0)
            else:
                s.update(strikes=0)
            s["cursor"]=incoming[-1]["id"]
            previous=s.get("last_input_ts")
            if previous is not None:
                events.insert(0,f"마지막 입력 후 {max(0,int(incoming[0]['ts']-previous))}초 지남")
            s["last_input_ts"]=incoming[-1]["ts"]
        elif s["mode"]=="scheduled":
            due=next((item for item in sorted(s["deferred"],key=lambda x:x["due"]) if item["due"]<=self.clock()),None)
            if not due:
                return None
            s["deferred"].remove(due)
            s["progress"]=due["progress"]
            events.append("예약 시각 도달 · 미결 사항: "+due["progress"])
            s.update(mode="ready",active=False,steps=0)
        if s["mode"]!="ready":
            return None
        if not s["left"]:
            # Do not consume pending inputs at a resource boundary.
            with j.tx():
                stored=j.load()
                stored["mode"]="budget"
                j.save(stored)
            return "budget"
        if not s["active"]:
            s["chain"]+=1
            s["active"]=True
            s["active_inputs"]=[]
        final=not s["continuous"] and s["steps"]>=2
        if final:
            events.append("이제 말하거나 그만둘 차례")
        allowed=min(s["left"],max(self.step_tokens,1024) if s["reasoning"] else self.step_tokens)
        try:
            plan=self.context.make(j,s,SOUL,incoming,events,allowed)
        except OverflowError as exc:
            with j.tx():
                stored=j.load()
                stored["mode"]="context"
                j.append("system","flag",str(exc))
                j.save(stored)
            return "context"
        before=snapshot(s)
        s["active_inputs"].extend({"id":r["id"],"actor":r["actor"],"text":r["body"],"time":stamp(r["ts"])} for r in incoming)
        with j.tx():
            # Durable reservation before invoking a potentially expensive model.
            stored=j.load()
            attempt=j.append("system","attempt",{"session":s["session"],"chain":s["chain"],
                    "inputs":[r["id"] for r in incoming],"allowance":allowed,
                    "estimated_prompt":plan.estimated,"floor":plan.floor,"recalled":plan.recalled,
                    "thinking":s["reasoning"]})
            stored["left"]=s["left"]-allowed
            stored["active"]=True
            stored["chain"]=s["chain"]
            stored["inflight"]=attempt
            j.save(stored)
        self.busy=True
        live_status=[]
        def record(row):
            with j.tx():
                j.append("aram","stream",{"attempt":attempt,"chunk":row})
        def status(text):
            live_status.append(text)
            self._live_status=text
            with j.tx():
                j.append("aram","status",text)
            self.notify({"kind":"status","text":text})
        try:
            a=self.model.generate(plan,thinking=s["reasoning"],record=record,status=status)
            if not isinstance(a,Action):
                raise RuntimeError("Backend returned invalid action")
            count=a.stats.get("eval_count")
            if type(count) is not int or not 1<=count<=allowed:
                raise RuntimeError("Invalid usage receipt")
        except BaseException as exc:
            with j.tx():
                stored=j.load()
                stored.update(inflight=None,mode="fault")
                if live_status:
                    stored["status"]=live_status[-1]
                j.append("system","flag",{"attempt":attempt,"failure":type(exc).__name__,"detail":str(exc)})
                j.save(stored)
            if isinstance(exc,(KeyboardInterrupt,SystemExit)):
                raise
            self.notify({"kind":"error","text":str(exc)})
            return "fault"
        finally:
            self.busy=False
            self._live_status=None
        with j.tx():
            s.update(left=s["left"]-count,inflight=None,steps=s["steps"]+1,
                     floor=plan.floor,anchor=plan.anchor,signals=[])
            if live_status or a.status:
                s["status"]=a.status or live_status[-1]
            if type(a.stats.get("prompt_eval_count")) is int and plan.estimated:
                # Only increase calibration after observed underestimation;
                # cached count is separate, and this is still not an exact tokenizer.
                actual=a.stats["prompt_eval_count"]
                base=plan.estimated/max(1.0,s["token_scale"])
                s["token_scale"]=max(s["token_scale"],actual/max(1,base)*1.08)
            for row in incoming:
                boundary=j.append("system","delivery",str(row["id"]))
                self.db.execute("insert or ignore into delivered values(?,?)",(row["id"],boundary))
            action_id=j.append("aram","action",{"attempt":attempt,"name":a.name,"args":a.args,
                    "text":a.text,"thinking":a.thinking,"stats":a.stats})
            msgs=list(plan.prefix)
            result=None
            rejected=False
            try:
                if a.stats.get("prompt_eval_count",0)+count>self.context.window:
                    s["mode"]="context"
                    raise ValueError("서버가 보고한 문맥 길이 한도 초과")
                if a.name=="say":
                    if not a.text.strip():
                        raise ValueError("Empty speech")
                    j.append("aram","say",a.text)
                    if any(p in a.text for p in ("기억나","기억해","아까 네가")) and not any(
                            m.get("role")=="tool" for m in plan.messages):
                        j.append("system","flag",{"action":action_id,"warning":"memory claim without tool evidence; heuristic"})
                    s.update(mode="scheduled" if s["deferred"] else "rest",active=False,reasoning=False,active_inputs=[])
                elif a.name=="invalid":
                    raise ValueError(a.error)
                else:
                    result=self._action(s,a)
            except ValueError as exc:
                rejected=True
                s["strikes"]+=1
                flag=j.append("system","flag",{"action":action_id,"error":str(exc)})
                result={"ok":False,"failure_id":flag,"error":str(exc)}
                if s["mode"]!="context" and (final or s["strikes"]>=2):
                    s["mode"]="repeat" if "반복" in str(exc) or "동일" in str(exc) else "invalid"
            # Ordinary public speech is only emitted after its transaction commits.
            if not rejected:
                s["strikes"]=0
            if a.name=="say" and not rejected:
                m={"role":"assistant","content":a.text+(f"〔지금: {a.status}〕" if a.status else "")+
                       f" ({stamp(self.clock())})"}
                msgs.append(m)
            elif a.call:
                m={"role":"assistant","content":f"〔지금: {a.status}〕" if a.status else "",
                   "tool_calls":[a.call]}
                msgs.append(m)
                receipt=j.append("tool","result",{"action":action_id,"result":result})
                msgs.append({"role":"tool","tool_name":a.name,"content":dump({"receipt":receipt,"result":result})})
            elif rejected:
                msgs.append({"role":"user","content":"[system] "+dump(result)+(f" · 마지막 상태: {a.status}" if a.status else "")})
            else:
                # Used only for deterministic backend implementations.
                msgs.append({"role":"assistant","content":dump({"action":a.name,"args":a.args})})
                msgs.append({"role":"user","content":"[system] "+dump(result)})
            if a.thinking and msgs:
                for m in reversed(msgs):
                    if m["role"]=="assistant":
                        m["thinking"]=a.thinking
                        break
            if not s["left"] and s["mode"]=="ready":
                s["mode"]="budget"
            if s["mode"]=="scheduled" and not s["left"]:
                s["mode"]="budget"
            group={"format":2,"chain":s["chain"],"before":before,"messages":msgs,
                   "mode":s["mode"],"stats":a.stats,"attempt":attempt,"estimated":plan.estimated,
                   "rebased":plan.rebased}
            j.append("system","exchange",group)
            j.save(s)
        if a.name=="say" and not rejected:
            self.notify({"kind":"say","text":a.text})
        elif a.name=="stay_silent" and not rejected:
            self.notify({"kind":"silent"})
        self.notify({"kind":"boundary","mode":s["mode"],"stats":a.stats})
        return s["mode"]

    def drive(self,wait):
        while not self.closed:
            result=self.advance()
            if result is not None:
                if not wait(0):
                    break
                continue
            s=self.state
            timeout=None
            if s["mode"]=="scheduled" and s["deferred"]:
                timeout=max(0,min(x["due"] for x in s["deferred"])-self.clock())
            if not wait(timeout):
                break

    def sleep(self):
        if self.closed:
            return
        if self.busy:
            raise RuntimeError("Sleep only at a model boundary")
        with self.journal.tx():
            s=self.state
            self.journal.append("system","sleep",str(s["session"]))
        self.close()

    def close(self):
        if not self.closed:
            self.closed=True
            self.journal.close()
            self.lease.close()
