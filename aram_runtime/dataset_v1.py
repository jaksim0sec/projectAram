"""Candidate dataset v1: synthetic author plans -> actual replay -> paired call rows.
No network, training, judge decisions, or automatic publication."""
import json
import re
from dataclasses import asdict
from hashlib import sha256
from unittest.mock import patch
from uuid import UUID
from .context import ScriptedAdapter
from .store import Store, dump, require, text
from .flat_protocol import WIRE, compile_flat, flat_messages
from .protocol import messages
from .loop import Runtime, Policy
from .cognition import CognitionV1, POLICY_VERSION
from .dynamics import Drive
from .observation import Measurement, ObservedTurn, observation_messages, parse_observation

VERSION = 1
DRIVES = (Drive(.5,.1,.25), Drive(.5,.1,.25))
KEYS = {"session","user","expect_reply","allow_memory","allow_state_updates","calls","expected_speech"}


def keys(obj, required, optional=()):
    require(isinstance(obj,dict) and set(required)<=set(obj)<=set(required)|set(optional), "invalid plan fields")


def identifier(v):
    require(isinstance(v,str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}",v), "invalid plan identifier")


def fingerprint(value):
    return sha256(dump(value).encode()).hexdigest()


def split_for(group_id):
    # Freeze group assignments before generation; related variants must share a group.
    bucket = int(sha256(("aram-data-v1:"+group_id).encode()).hexdigest()[:8],16)%100
    return "train" if bucket<80 else "validation" if bucket<90 else "test"


class Capture(ScriptedAdapter):
    wire_format = WIRE

    def __init__(self, outputs, cognition):
        self.outputs = iter(outputs)
        self.cognition = cognition
        self.rows = []

    def generate(self,bundle):
        raw = next(self.outputs)
        canonical = compile_flat(raw,bundle)
        self.rows.append({"kind":"dialogue","flat":{"prompt":flat_messages(bundle),
            "completion":[{"role":"assistant","content":raw}]},
            "json":{"prompt":messages(bundle),"completion":[{"role":"assistant","content":dump(canonical)}]},
            "canonical":canonical,"snapshot_digest":fingerprint(bundle),
            "state_before_call":asdict(self.cognition.snapshot()) if self.cognition else None})
        return raw


def replay(plan, *, include_trajectory=False):
    """Reject a whole episode if any call fails. Return candidate, not accepted SFT."""
    keys(plan,("version","episode_id","group_id","world_id","seed","mode","turns"))
    require(type(plan["version"]) is int and plan["version"]==VERSION, "invalid version")
    for key in ("episode_id","group_id","world_id"): identifier(plan[key])
    require(type(plan["seed"]) is int and 0<=plan["seed"]<=2147483647, "invalid seed")
    require(plan["mode"] in ("protocol","cognition"), "invalid mode")
    require(isinstance(plan["turns"],list) and 1<=len(plan["turns"])<=32,"invalid turns")
    # Per-episode namespace, stable time, fallback search. CPU byte budgets are not tokens.
    prefix=int(fingerprint([plan["episode_id"],plan["seed"]])[:24],16)<<32
    counter=iter(range(1,1000000))
    rows=[]
    trajectory=None
    with patch("aram_runtime.store.uuid4",side_effect=lambda:UUID(int=prefix+next(counter))), patch("aram_runtime.store.now",return_value="2000-01-01T00:00:00+00:00"):
        store=Store(":memory:",use_fts=False)
        try:
            cog=CognitionV1(store,DRIVES) if plan["mode"]=="cognition" else None
            sessions={}
            for n,turn in enumerate(plan["turns"]):
                keys(turn,KEYS,("observation","recall_query") if cog else ())
                identifier(turn["session"])
                text(turn["user"],4096)
                for k in ("expect_reply","allow_memory","allow_state_updates"):
                    require(type(turn[k]) is bool,"invalid policy flag")
                require(isinstance(turn["calls"],list) and 1<=len(turn["calls"])<=3,"invalid calls")
                require(isinstance(turn["expected_speech"],list) and len(turn["expected_speech"])<=3,"invalid expected speech")
                for s in turn["calls"]: text(s,32768)
                for s in turn["expected_speech"]: text(s,4096)
                if turn["session"] not in sessions: sessions[turn["session"]]=store.session()
                sid=sessions[turn["session"]]
                eid=store.append(sid,"user",turn["user"])
                observed=None
                if cog:
                    require(not turn["allow_memory"] and not turn["allow_state_updates"],"cognition remains read-only")
                    o=turn.get("observation")
                    keys(o,("proposal","elapsed"),("measurement",))
                    parse_observation(o["proposal"],turn["user"])
                    measurement=None
                    if "measurement" in o:
                        m=o["measurement"]
                        keys(m,("evidence",),("progress","fulfillment"))
                        measurement=Measurement(m["evidence"],tuple(m["fulfillment"]) if "fulfillment" in m else None,m.get("progress"))
                    observed=ObservedTurn(o["proposal"],o["elapsed"],measurement)
                    rows.append({"kind":"observer","turn_index":n,"call_index":0,
                         "flat":{"prompt":observation_messages(turn["user"]),"completion":[{"role":"assistant","content":o["proposal"]}]}})
                adapter=Capture(turn["calls"],cog)
                result=Runtime(store,adapter,Policy(allow_memory=turn["allow_memory"],allow_state_updates=turn["allow_state_updates"] ),cognition=cog).run(sid,eid,expect_reply=turn["expect_reply"],observation=observed,recall_query=turn.get("recall_query"))
                require(result["status"]=="ok" and result["speech"]==turn["expected_speech"] and result["calls"]==len(turn["calls"]),"episode replay failed or unused teacher call")
                for i,r in enumerate(adapter.rows):
                    rows.append(r|{"turn_index":n,"call_index":i+1})
            if include_trajectory and cog is not None:
                trajectory=cog.trajectory()
        finally:
            store.close()
    metadata={"schema_version":VERSION,"episode_id":plan["episode_id"],"group_id":plan["group_id"],"world_id":plan["world_id"],"split":split_for(plan["group_id"]),"plan_digest":fingerprint(plan),"policy_version":POLICY_VERSION,"review_status":"unreviewed"}
    result={"metadata":metadata,"rows":[r|{"row_digest":fingerprint(r)} for r in rows]}
    if include_trajectory and trajectory is not None:
        result["trajectory"]=trajectory
    return result


def replay_batch(plans):
    """Exact duplicate/cross-group world leakage gate; semantic dedup is separate."""
    ids,worlds,signatures=set(),{},{}
    result=[]
    for p in plans:
        item=replay(p)
        m=item["metadata"]
        require(m["episode_id"] not in ids,"duplicate episode")
        ids.add(m["episode_id"])
        group=m["group_id"]
        world=m["world_id"]
        require(worlds.setdefault(world,group)==group,"world split group conflict")
        sig=fingerprint([x["user"].strip() for x in p["turns"]])
        require(signatures.setdefault(sig,group)==group,"exact transcript split group conflict")
        result.append(item)
    return result
