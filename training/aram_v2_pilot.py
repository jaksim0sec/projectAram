"""Producer-only assignments and pilot analysis; these fields never enter a ticket."""
from collections import Counter, defaultdict
from aram_chain import require

TARGETS = {
    "scenario": dict(zip((f"S{i:02}" for i in range(1,9)), (40,40,30,30,40,20,30,20))),
    "activity_mode": dict(M01=75,M02=80,M03=75,M04=20),
    "logical_primary": dict(epistemic=40,scope=35,conditional=30,causality=25,relational=20,untargeted=100),
    "chain": dict(ordinary=75,attribution=50,transfer=50,correction=40,preference=35),
}
MATCH = ("trajectory_id","family","collection","history_profile","activity_mode","logical_primary","length_bin")
SETUP = ("policy","fixture_refs","local_answers","dictionary_refs","parent")
FIELDS = {"route","setup"} | set(MATCH) | {"coverage_ids","scenario","chain","goal","alternate","failure","calls"}


def assignments(allocation, splits, registry):
    require(isinstance(allocation,dict) and set(allocation)=={"stage","schema","slots"} and
            allocation["schema"]=="aram-author-orders-v1" and allocation["stage"] in ("batch","first-pilot"),
            "missing signed author orders")
    slots=allocation["slots"]
    require(isinstance(slots,list) and slots,"empty author orders")
    known=set().union(*registry.values())
    orders={}
    for slot in slots:
        require(isinstance(slot,dict) and set(slot)==FIELDS,"invalid slot fields")
        require(all(isinstance(slot[k],str) and slot[k].strip() for k in FIELDS-{"coverage_ids","calls","route","setup"}),
                "blank slot field")
        require(isinstance(slot["route"],list) and slot["route"] and isinstance(slot["setup"],dict) and
                set(slot["setup"])==set(SETUP),"missing assigned route or setup")
        ids=slot["coverage_ids"]
        require(isinstance(ids,list) and all(isinstance(x,str) for x in ids) and
                len(ids)==len(set(ids)) and set(ids)<=known and slot["scenario"] in ids,"invalid coverage")
        require(all(slot[k] in target for k,target in TARGETS.items()) and slot["family"] in splits and
                slot["length_bin"] in ("short","medium","long","linked"),"invalid slot allocation")
        require(isinstance(slot["calls"],dict) and slot["calls"],"missing supervised calls")
        for cid,anchors in slot["calls"].items():
            require(isinstance(cid,str) and cid.strip() and isinstance(anchors,dict) and
                    set(anchors)=={"visible_before","focus_after","effect"} and
                    all(isinstance(v,str) and v.strip() for v in anchors.values()),"invalid call anchors")
        require(slot["trajectory_id"] not in orders,"duplicate trajectory slot")
        orders[slot["trajectory_id"]]=slot
    require(set(splits)=={s["family"] for s in slots},"unassigned family")
    if allocation["stage"]=="first-pilot":
        for k,target in TARGETS.items():
            require(Counter(s[k] for s in slots)==target,"pilot allocation mismatch: "+k)
            train=Counter(s[k] for s in slots if splits[s["family"]]=="train")
            require(train=={key:v*4//5 for key,v in target.items()},"training allocation mismatch: "+k)
        require(Counter(splits.values())==dict(train=40,validation=5,sealed=5),"pilot split mismatch")
        for family in splits:
            group=[s for s in slots if s["family"]==family]
            require(len(group)==5 and len({s["history_profile"] for s in group})==5,"five assigned histories required")
    return orders


def route(source):
    # Author fills only supervised targets. A priming context or diagnostic
    # generation can teach a later call the answer and must be planned too.
    return [{k:v for k,v in op.items() if not (k=="target" and op.get("purpose")=="supervised")}
            for op in source["operations"]]


def check_source(source, orders):
    slot=orders.get(source["trajectory_id"])
    require(slot is not None and all(slot[k]==source[k] for k in MATCH),"source outside assignment")
    require(sorted(slot["coverage_ids"])==sorted(source["coverage_ids"]),"unassigned coverage")
    require(slot["setup"]=={k:source[k] for k in SETUP},"unassigned runtime or fixture setup")
    calls={op["call_id"]:op for op in source["operations"] if op.get("purpose")=="supervised"}
    require(calls.keys()==slot["calls"].keys(),"missing or unassigned supervised call")
    for cid,op in calls.items():
        anchors=slot["calls"][cid]
        require(op["expected"]["next_focus"]==anchors["focus_after"] and
                op["expected"]["effect_oracle"]==anchors["effect"],"changed call oracle")
    require(route(source)==slot["route"],"changed event order, context target or receipt contract")


def check_replay(source, replay, slot, bins):
    count=sum(r["op"]=="invoke" and r["status"]=="commit" for r in replay["operations"])
    if source["length_bin"]=="linked":
        require(source["parent"] is not None,"linked length without parent")
    else:
        lo,hi=bins[source["length_bin"]]
        require(lo<=count<=hi,"committed length outside assigned bin")
    for op,r in zip(source["operations"],replay["operations"]):
        if op.get("purpose")=="supervised":
            anchors=slot["calls"][op["call_id"]]
            require(anchors["visible_before"] in r["messages"][1]["content"],"assigned evidence absent before call")
            focus=anchors["focus_after"]
            require(focus in r["result"]["conclude"] and focus in r["next_messages"][1]["content"],
                    "assigned focus absent from committed handoff or next input")


def count_trajectory(summary, split, slot, src, replay, rows):
    out=summary.setdefault(split,defaultdict(Counter))
    for k in (*TARGETS,"length_bin"):
        out[k][slot[k]]+=1
    out["families"][src["family"]]+=1
    out["declared_coverage"].update(src["coverage_ids"])
    out["calls"].update(op["purpose"] for op in src["operations"] if op["op"]=="invoke")
    out["opportunities"].update(q["role"]+"/"+q["status"] for q in replay["scoring_opportunities"])
    if any(q["role"]=="appraisal" and q["status"]=="eligible" for q in replay["scoring_opportunities"]):
        out["eligible_trajectories"]["appraisal"]+=1
    out["role_rows"].update(r["role"] for r in rows)
    pairs={(r["pair_id"],r["role"],r["gold_label"]) for r in rows if r["role"]!="cognition"}
    out["gold_opportunities"].update(role+"/"+label for _,role,label in pairs)
