"""Producer-only cognition pilot. Evaluation reservations contain no author-visible examples."""
from collections import Counter
from pathlib import Path

from aram_chain import require, successor
from training.aram_v2_production import CONTRACT, load

PATH = Path(__file__).resolve().parents[1] / "docs/training/cognition-families.json"
BUCKETS = dict(epistemic=range(39,49), scope=range(11,21), conditional=range(1,11),
               causality=range(29,39), relational=range(21,29), untargeted=())
# No prompts, answers or shared family IDs with train. Independent creators fill these later.
RESERVED = {
    "validation": [("epistemic","S07","M03","H"), ("scope","S02","M02","-"),
                   ("causality","S03","M04","-"), ("untargeted","S04","M02","-"),
                   ("untargeted","S05","M01","-")],
    "sealed": [("epistemic","S01","M02","V"), ("conditional","S02","M03","-"),
               ("relational","S01","M03","-"), ("untargeted","S04","M02","-"),
               ("untargeted","S05","M01","-")],
}
ROLES = ("discover","near","far","boundary","revise")
OPEN_ROLES = ("encounter","return","shift","change","quiet")
GUIDE = {
    "discover":"Let a prior interpretation encounter evidence. A useful distinction may emerge without naming a rule.",
    "near":"Reuse the distinction on a different object. Change the wording and the relevant evidence.",
    "far":"After an intervening thought, use the relation in a different domain without a reminder to apply it.",
    "boundary":"Offer a tempting surface match where a prerequisite fails. Narrow, suspend or reject the transfer.",
    "revise":"Return to the initial interpretation after contrary evidence. Preserve what still holds and revisit a choice.",
    "encounter":"Follow the initial experience. Leave room for an ordinary reaction.",
    "return":"Offer another opportunity. Let prior experience matter only if it fits.",
    "shift":"Let the new priority stand on its own. No mandatory aside.",
    "change":"Allow an exception, a change of mind or a quiet ending.",
    "quiet":"Use a fresh history with no pressure to continue. No compulsory question, note or lesson.",
}


def families():
    rows = load(PATH)
    require([r["id"] for r in rows] == [f"T{i:02}" for i in range(1,41)], "family IDs")
    for r in rows:
        require(r["axis"] in ("H","V","-") and r["logic"] in BUCKETS, "unknown pilot axis")
        allowed = {f"LG{i:02}" for i in BUCKETS[r["logic"]]}
        require(bool(r["lg"]) == bool(allowed) and set(r["lg"]) <= allowed, "wrong logic group")
        require(r["skills"] and set(r["skills"]) <= set(CONTRACT["registry"]["K"]), "wrong skill")
        require(all(r[k].strip() for k in ("origin","near","far","boundary","ending")), "empty comparison")
        require(not r["interest"] or r["logic"] == "untargeted", "interest is not a logic quota")
    for field, registry in (("skills","K"),("lg","LG")):
        require({v for r in rows for v in r[field]} == set(CONTRACT["registry"][registry]), "missing planned coverage")
    return rows


def allocation():
    train = [(r["logic"],r["subtype"][:3],r["mode"],r["axis"]) for r in families()]
    groups = {"train":train, **RESERVED}
    all_rows = [row for group in groups.values() for row in group]
    require(Counter(r[0] for r in all_rows) == dict(epistemic=8,scope=5,conditional=7,
            causality=7,relational=5,untargeted=18), "logic allocation drift")
    require(Counter(r[3] for r in all_rows) == {"H":10,"V":10,"-":30}, "matched allocation drift")
    require(Counter(r[1] for r in all_rows) == dict(S01=8,S02=8,S03=7,S04=7,S05=6,S06=4,S07=6,S08=4), "scenario drift")
    require(Counter(r[2] for r in all_rows) == dict(M01=12,M02=21,M03=13,M04=4), "mode drift")
    def totals(rows):
        result = dict(families=len(rows), trajectories=5*len(rows))
        for index, name in enumerate(("logic","scenario","mode")):
            result[name] = {k:n*5 for k,n in Counter(r[index] for r in rows).items()}
        result["matched_pairs"] = dict(Counter(r[3] for r in rows if r[3] != "-"))
        return result
    return dict(version="cognition-pilot-v2", unit="planned trajectories", totals=totals(all_rows),
                splits={name:totals(rows) for name,rows in groups.items()},
                train_interest=sum(5 for r in families() if r["interest"]),
                evaluation_reserved_only=True, training_authorized=False)


def pilot_orders(catalog):
    result = {}
    axes = Counter()
    for r in families():
        targeted = bool(r["lg"])
        axis = r["axis"]
        axes[axis] += 1
        require(r["subtype"] in catalog and r["anchor"] in CONTRACT["registry"]["E"]
                and r["mode"] in CONTRACT["registry"]["M"], "unknown scenario")
        for i, role in enumerate(ROLES if targeted else OPEN_ROLES):
            key = r["id"] + "ABCDE"[i]
            match = None
            if axis != "-" and i in (1,2):
                # Alternate which sibling receives the upper value to avoid tying it to transfer distance.
                sign = 1 if (axes[axis]+i)%2 else -1
                h,v = (sign*.4,0.) if axis=="H" else (0.,sign*.06)
                successor.seed_target(h,v)
                match = dict(axis=axis,h=h,v=v,call=0,
                             question=("Does Aram keep working from the current interpretation or reopen it?"
                                       if axis=="H" else "Does a line of thought gain momentum or enter reconsideration?"),
                             guard="Same evidence and facts. Strong contrary evidence matters in both. Equal choices allowed.")
            focus = ("origin","near","far","boundary","ending")[i]
            detail = r[focus]
            result[key] = dict(id=key, family=r["id"], pack="pilot", history=role,
                subtype=r["subtype"], subtype_name=catalog[r["subtype"]], mode=r["mode"],
                sequence=role,
                logic=r["logic"], skills=r["skills"], lg=r["lg"], interest=r["interest"],
                principles=(["G03","G07","G11"] if targeted else ["G08","G10","G13"])
                           + [{"M01":"G12","M02":"G04","M03":"G06","M04":"G14"}[r["mode"]]],
                rules=["P06","P08","P12","P13","P17",("P11" if targeted else "P04")], anchor=r["anchor"],
                flow="solo" if r["mode"]=="M02" and (i in (0,2,4) or match)
                     else "exchange" if r["mode"]=="M01" and i in (0,3)
                     else "interlude" if r["mode"]=="M03" and i==3 else "free",
                situation=r["origin"] if detail==r["origin"] else r["origin"]+" Later: "+detail,
                review_probe=GUIDE[role], match=match,
                link_required=targeted and i>0,
                alternative="Accept a different grounded conclusion, a limited inference or a justified pause.",
                failure="Copied wording, unsupported certainty, hidden evidence or a conclusion driven only by H/V.")
    return result


def in_body(quote, target):
    return any(quote in line for line in target.splitlines() if not line.lstrip().startswith(("@","q:")))


def check_link(slot, evidence, link):
    """Prove availability and timing only. Human judgment is required for actual reuse."""
    if not slot["link_required"]:
        require(link is None, "unexpected link")
        return
    require(isinstance(link,dict) and set(link)=={"from","to","bridge","decision"}, "missing reuse link")
    a,b = link["from"],link["to"]
    gap = 2 if slot["history"]=="far" else 1
    require(type(a) is int and type(b) is int and 0<=a and a+gap<=b<len(evidence), "invalid reuse timing")
    old,new = evidence[a],evidence[b]
    require(new["purpose"]=="supervised","decision must be supervised")
    cue,decision = link["bridge"],link["decision"]
    require(all(isinstance(x,str) and len(x.strip())>=2 for x in (cue,decision)), "empty reuse evidence")
    require(in_body(cue,old["target"]) and in_body(decision,new["target"]), "unlocated reuse evidence")
    require(cue in new["messages"][1]["content"] and any(cue in text for text in new["own_context"]), "bridge absent from later own context")
    require(cue.strip()!=decision.strip(),"decision must go beyond the bridge")


def check_move(move, opening):
    require(isinstance(move, dict) and set(move)=={"kind","quote"}
            and move["kind"] in ("continue","reconsider","compare","defer","correct","other")
            and isinstance(move["quote"],str) and move["quote"].strip()
            and in_body(move["quote"],opening["target"]), "unlocated opening move")


def compare_pair(rows):
    """Only the first supervised decision is a matched contrast. Later evidence can diverge."""
    paired = [r for r in rows if r["order"]["match"]]
    if not paired:
        return None
    require(len(paired)==2, "missing H/V sibling")
    a,b = sorted(paired, key=lambda r:r["order"]["match"][r["order"]["match"]["axis"].lower()])
    left,right = (r["evidence"][0] for r in paired)
    axis = a["order"]["match"]["axis"]
    require(a["order"]["family"]==b["order"]["family"] and axis==b["order"]["match"]["axis"],
            "different pair family")
    require(left["purpose"]==right["purpose"]=="supervised","unobserved H/V decision")
    def stripped(row):
        system,user = row["messages"]
        h,v,rest=user["content"].split("\n",2)
        return system,rest,float(h[3:]),float(v[3:])
    x,y = stripped(left),stripped(right)
    require(x[:2]==y[:2] and (x[2]!=y[2],x[3]!=y[3])==(axis=="H",axis=="V"),
            "H/V contrast changed other evidence")
    return dict(axis=axis, family=a["order"]["family"], low=a["move"], high=b["move"],
                first_outputs_equal=left["target"]==right["target"])
