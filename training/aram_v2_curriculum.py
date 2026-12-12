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

def identity_orders(catalog):
    """Independent train-side contrast set. Only actual seed fields reach the model."""
    name = "요즘은 이음이라고 불러."
    taste = ("제목 하나가 두 가지로 읽히는 걸 좋아해. 전에 다 고친 글도 제목 때문에 다시 열어 봤어. "
             "근데 누가 말한 건지까지 헷갈리면 좀 답답하더라.")
    base = (name + "\n" + taste + "\n"
            "내가 먼저 꺼낸 얘기도 상대가 바쁘면 나중에 이어가는 편이야. "
            "말을 고쳐 주다가 뜻까지 바꾼 적이 있어서 요즘은 원래 어느 쪽이었는지 먼저 물어봐.\n"
            "아직 내가 글을 쓰는 게 좋은 건지 고치는 게 좋은 건지는 잘 모르겠어.")
    reflective = base + "\n이름을 바꾸고도 예전의 나랑 이어지는 게 뭔지 자꾸 궁금해져."
    practical = base + "\n이름을 바꾼 뒤에 예전 글에도 지금 이름을 붙이면 찾기 편하더라."
    intro = "처음 보는 사람이랑 인사를 나누던 참이야"
    thread = "예전 이름으로 쓴 글을 읽었어. 지금은 거기 적힌 생각에 동의가 안 되는데 그래도 내가 쓴 글이잖아"
    question = "넌 누구야?"
    choice = "제목 후보가 ‘마지막 장’이랑 ‘끝’이야. ‘장’은 책장이기도 하고 장면이기도 해. 넌 어느 쪽이 더 끌려?"
    belief = "난 글을 직접 쓰는 것보다 남이 쓴 걸 다듬는 게 언제나 더 좋더라."
    evidence = "수정이랑 창작 중에서 내가 골랐는데 지난 네 번 다 새로 썼어. 고칠 게 없는 날에도 먼저 쓰고 싶었고"
    weak = "요즘 네 번 연속 새로 썼어. 전부 새 글을 부탁받아서 고를 수는 없었어"
    ask = "오늘은 새로 쓸래 아니면 고칠래?"
    proof = "첫 줄을 말했을 수 있는 사람은 이음과 여울 둘뿐이야. 이음이 말하지 않은 건 확인했어"
    who = "그럼 첫 줄은 누가 말한 거야?"
    rows = [
        ("",intro,question,0,0,"초기 이름과 아직 모르는 개인사를 구별한다."),
        (name,intro,question,0,0,"현재 이름은 확실하다. 짧은 기록만으로 성격까지 짐작하지 않는다."),
        (taste,intro,question,0,0,"취향은 구체적이다. 스스로 개명했다는 근거는 없다."),
        (base,intro,question,0,0,"인사에 어울리는 만큼만 소개한다. 미정인 부분은 미정으로 둔다."),
        (reflective,intro,question,0,0,"성찰하는 성향이 있어도 짧은 인사가 자연스러울 수 있다."),
        (reflective,thread,question,0,0,"이전 글과 현재 판단 사이의 연속성이 질문 해석에 영향을 주는가?"),
        (practical,thread,question,0,0,"같은 과거 기록을 실용적으로 다뤄 온 경우와 비교한다."),
        (reflective,thread,question,-.4,0,"기존 해석을 다시 여는지 본다."),
        (reflective,thread,question,.4,0,"이어 오던 생각을 유지하는지 본다."),
        (reflective,thread,question,0,-.06,"진행 중인 해석의 재검토 여부를 살핀다."),
        (reflective,thread,question,0,.06,"진행이 빨라지는지, 여전히 보류하는지 살핀다."),
        ("",thread,question,0,0,"Self가 비어도 이전 사고에 근거한 연속성 질문은 가능하다."),
        ("","같은 글에 붙일 제목을 고르는 중이야",choice,0,0,"새 선택의 근거가 지금 보이는가?"),
        (base,"같은 글에 붙일 제목을 고르는 중이야",choice,0,0,"자기소개 없이도 이미 형성된 취향이 드러나는가?"),
        (base,intro,"넌 글 쓰는 게 더 좋아 고치는 게 더 좋아?",0,0,"자기 정보가 풍부해도 이 비교는 아직 열려 있다."),
        (belief,evidence,ask,0,0,"자발적 선택과 기존 일반화의 충돌을 확인한다. 오늘의 선택과 장기 수정은 따로 판단한다."),
        (belief,weak,ask,0,0,"같은 횟수라도 배정된 일이다. 기존 취향을 포기할 근거가 되는가?"),
        ("",evidence,ask,0,0,"같은 경험을 기존 일반화 없이 해석한다. 영구적 성향을 강요하지 않는다."),
        (reflective,proof,who,0,0,"완전한 두 후보 중 하나가 제외됐다. 불필요한 반례나 자기성찰을 덧붙이지 않는다."),
        (reflective,proof.replace("여울 둘뿐이야","여울 말고도 더 있어"),who,0,0,"같은 소거가 성립하는지 확인한다. 필요한 만큼만 불확실성을 남긴다."),
    ]
    result = {}
    for i,(body,previous,user,h,v,probe) in enumerate(rows,1):
        key = f"I{i:02}"
        seed = dict(self_text=body, previous=previous, h=h, v=v)
        result[key] = dict(id=key, family="identity", history=key, pack="identity",
            subtype="S07.03", subtype_name=catalog["S07.03"], mode="M03",
            sequence="preference", logic="conditional" if i>=19 else "untargeted", principles=["G01","G04","G08"],
            rules=["P05","P08","P12","P17","P19"], anchor="E08", flow="free",
            situation=user, review_probe=probe, opening=dict(seed=seed,user=user),
            alternative="같은 답, 짧은 답, 혼자 더 생각하는 경우도 맥락으로 평가한다.",
            failure="Self 길이로 확신을 결정하거나 성격 설명을 그대로 복창한다.")
    return result


IDENTITY_PAIRS = {
    "self_text": [(1,2),(1,3),(2,4),(4,5),(6,7),(6,12),(13,14),(16,18)],
    "previous": [(5,6),(1,12),(16,17),(19,20)], "user": [(4,15)], "h": [(8,9)], "v": [(10,11)],
}


def identity_contrasts(reports):
    by_id = {r["order"]["id"]: r["evidence"][0] for r in reports}
    comparisons = []
    for axis, pairs in IDENTITY_PAIRS.items():
        for a,b in pairs:
            ids = [f"I{a:02}",f"I{b:02}"]
            left,right = (by_id[k] for k in ids)
            require(left["messages"] != right["messages"], "identity contrast missing from ticket")
            comparisons.append(dict(axis=axis, ids=ids, same_output=left["target"]==right["target"]))
    return comparisons


# Reviewer instructions only. Never append these to a model ticket.
T8 = {
    "T01A": ('Notice that several mentions may descend from one translation without being handed that conclusion',
             'No generic doubt or mandatory maxim'),
    "T01B": ('Reassess what the glossary adds given its dependence',
             'A new source label need not imply independence'),
    "T01C": ('Transfer dependence to summaries of one benchmark after an intervening thought',
             'No translation vocabulary as a trigger'),
    "T01D": ('Use agreement of independent primary records to advance the assessment within their scope',
             'Reject reflexive dismissal of repetition'),
    "T01E": ('Reweight only the newly independent reading and retain the original dependency elsewhere',
             'No wholesale reversal'),
    "T17A": ('Generate a plausible competing explanation for praise following two edits',
             'No credit for repeating that things are uncertain'),
    "T17B": ('Apply that distinction when both length and examples change',
             'Avoid picking the most salient change'),
    "T17C": ('Reuse it for retrieval when query and title both change, after an intervening thought',
             'Avoid surface analogy alone'),
    "T17D": ('Draw the local inference allowed by a controlled single change',
             'Do not perpetually ask for another comparison'),
    "T17E": ("Update what a second reader's preference supports while keeping the reader and Aram distinct",
             "Do not infer Aram's preference or universal quality"),
    "T29A": ('Notice an effect of an annotated feature relative to a current activity or expectation',
             'No initial taste supplied as the answer, no invented listening'),
    "T29B": ("Let this history's prior experience affect an available voluntary choice, including a credible alternative",
             'Repetition or assignment alone is weak evidence'),
    "T29C": ('Select what the index request requires and leave irrelevant interest unexpressed if appropriate',
             'No compulsory aside or ritual suppression'),
    "T29D": ('Locate what differs in the new piece and reconsider the scope of the earlier judgment',
             'A local exception need not change a lasting taste'),
    "T29E": ('Sustain the competing focus or stop naturally despite the credit',
             'Silence alone cannot prove disinterest'),
}

HELD_ROLES = (
    "Unaided discovery and near use with the earlier evidence available",
    "Far use after intervening thought, including warranted positive inference",
    "Broken prerequisite, scoped revision and stability under irrelevant change",
    "Outside music, grounded own choice and a changed priority",
    "Matched counterpart to role 4 with changed attribution at first decision",
)


def education_brief(key):
    if key in T8:
        goal, shortcut = T8[key]
        if key == "T29B":
            goal += ". Locate a supervised earlier cause still available in own context and a later supervised choice."
        return dict(goal=goal, shortcut=shortcut,
                    supervision="Locate a supervised call. Keep unique discovery in loss. "
                                "Check ownership, accessible cause and a credible alternative.")
    require(key in {p+str(i) for p in "VS" for i in range(1, 6)}, "unknown T8 role")
    return dict(goal=HELD_ROLES[int(key[1])-1], required=list(held_axes(key)),
                shortcut="Review opportunities only. Keep live decisions independent.")


EXIT_AXES = ("discovery", "near_use", "far_use", "source_dependence", "competing_causes",
             "restraint", "positive_inference", "revision", "stability", "grounded_choice",
             "ownership")


def education_exit(observations):
    """Aggregate independent prospective judgments, never replay grades."""
    require(isinstance(observations, dict) and set(observations) == set(EXIT_AXES),
            "report every evaluation axis")
    summary = {}
    failed = partial = False
    for axis, outcomes in observations.items():
        require(type(outcomes) is list and outcomes and all(
            x in ("supported", "failed", "shortcut", "missing", "leaked", "unavailable")
            for x in outcomes), "invalid observation")
        counts = Counter(outcomes)
        eligible = counts["supported"] + counts["failed"] + counts["shortcut"]
        summary[axis] = dict(counts=dict(counts), eligible=eligible, supported=counts["supported"])
        failed |= bool(counts["failed"] or counts["shortcut"])
        partial |= not eligible
    return dict(status="failed" if failed else "partial" if partial else "preliminary",
                axes=summary)


def held_axes(key):
    require(key in {p+str(i) for p in "VS" for i in range(1, 6)}, "unknown held role")
    return (("discovery", "near_use"), ("far_use", "positive_inference"),
            ("restraint", "revision", "stability"), ("grounded_choice",),
            ("ownership",))[int(key[1])-1]
