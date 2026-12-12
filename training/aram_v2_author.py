"""Bounded cognition-v1 commissioning drafts. No approval, delivery or weight access."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE, require, successor
from training import aram_v2_exp1 as trainer, aram_v2_curriculum as curriculum
from training.aram_v2_production import CONTRACT, load, load_production_adapter, tokenizer_identity

PLAN = Path(__file__).resolve().parents[1] / "docs/training/cognition-commission.json"
COMMANDS = successor.note_commands(Policy().commands + ("note",))
SLOT_FIELDS = "pack flow review_probe id family history subtype mode sequence logic principles rules anchor situation alternative failure".split()


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def subtypes():
    catalog = PLAN.with_name("ARAM_V2_DATA_RULES.md").read_text(encoding="utf-8")
    families = {}
    for line in catalog.split("## L3/L4 —",1)[1].split("## L5",1)[0].splitlines():
        if line.startswith("| S0"):
            _, family, items, _ = line.split("|")
            for i, item in enumerate(items.strip().rstrip(".").split("; "), 1):
                families[f"{family.split()[0]}.{i:02}"] = item
    return families


FLOWS = {
    "solo": "No user or external question. At least two consecutive supervised calls, silent or thinking aloud.",
    "interlude": "After a user event, allow two consecutive self-directed supervised calls. No reply required.",
    "exchange": "Include a user event and addressed speech in either order. Aram can initiate.",
    "free": "Follow the situation. No required pattern of conversation.",
}


def preference_review(slot):
    key = slot["id"]
    focus = "취향이 등장할 때만 검토한다. 관련 없는 장면에 억지로 넣지 않는다."
    if key in ("C1","D1","A1") or slot.get("interest") and key.endswith("A"):
        focus = "Self에 없는 관심이 생기는 장면. 어떤 차이가 왜 끌렸는지 앞선 경험에서 찾을 수 있어야 한다."
    elif key in ("C2","D2","A2") or key=="T29B":
        focus = "배정·미해결·타인의 평가만으로 좋아한다고 단정하지 않는다."
    elif key in ("C3","C4","C5","D4","T27B","T27C","T28B","T28C","T30B","T30C"):
        focus = "이미 Self에 있는 구체적 취향을 그대로 쓴다. 형성 이유를 반복하지 않는다. 무관하면 언급하지 않는다."
    elif key=="T30D":
        focus = "드문 Self 수정. 여러 번 자유롭게 고른 결과가 기존 믿음과 어긋난다. 달라진 범위만 고치고 나머지는 보존한다."
    elif key in ("D5","T27D","T28D","T29D"):
        focus = "이미 좋아하는 대상도 이번에는 별로일 수 있다. 한 번의 예외로 Self 전체를 뒤집지 않는다."
    return dict(focus=focus, basis="Self에 없으면 현재 보이는 구체적 경험과 해석을 확인한다. 외부 평이나 반복 횟수만으로 대체하지 않는다.",
                intensity="좀 괜찮다부터 너무 좋다까지 대상과 강도에 맞춘다. 순간의 세기와 지속성은 별개다. q나 H/V로 등급을 정하지 않는다.")


HISTORY_GUIDE = ("보통은 살아온 이력의 중간에서 시작한다. 관심의 출처와 그동안 형성된 Self를 함께 설계한다. "
                 "각 호출은 실제 입력에 노출된 정보로만 쓴다. 미조회 Note와 지난 출력의 누락된 부분은 근거가 아니다. "
                 "빈 상태는 명시적인 초기 조건 실험에만 쓴다.")


def brief(slot):
    """Resolve actual catalog descriptions for producers only."""
    catalog = PLAN.with_name("ARAM_V2_DATA_RULES.md").read_text(encoding="utf-8")
    rows = {}
    for line in catalog.splitlines():
        if line.startswith("| "):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows[cells[0].split()[0]] = cells
    method = PLAN.with_name("ARAM_V2_SCENARIO_METHOD.md").read_text(encoding="utf-8")
    skills = {line.split("|")[1].strip():line for line in method.splitlines() if line.startswith("| K")}
    return dict(order=slot, history_guide=HISTORY_GUIDE,
                **({"education": curriculum.education_brief(slot["id"])}
                   if slot["id"] in curriculum.T8 else {}),
                memory_review="7칸에 남은 기록마다 현재 관련성과 출처를 확인한다. 최신 기록도 무관할 수 있고 뒤쪽 기록이 결정적일 수 있다. 무관한 기록은 언급하지 않는다.", preference_review=preference_review(slot), flow=FLOWS[slot["flow"]], skills=[skills[k] for k in slot.get("skills",[])],
                L1=[rows[k][1:] for k in slot["principles"]],
                L2=[rows[k][1:] for k in slot["rules"]],
                L3=rows[slot["subtype"][:3]][0], L4=slot["subtype_name"],
                L5=rows[slot["anchor"]][1:])


def orders(pack="core"):
    from training.aram_v2_pilot import TARGETS
    families = defaultdict(lambda: defaultdict(set))
    slots = {}
    catalog = subtypes()
    for row in load(PLAN):
        require(set(row) == set(SLOT_FIELDS), "invalid order fields")
        require(all(isinstance(row[k], str) and row[k].strip() for k in SLOT_FIELDS
                    if k not in ("principles", "rules")), "empty order")
        require(row["pack"] in ("core", "interest") and row["flow"] in FLOWS, "unknown pack or flow")
        require(row["subtype"] in catalog, "invalid scenario subtype")
        row["subtype_name"] = catalog[row["subtype"]]
        require(row["sequence"] in TARGETS["chain"] and row["mode"] in TARGETS["activity_mode"]
                and row["logic"] in TARGETS["logical_primary"], "unknown pilot axis")
        for key, registry in (("principles","G"), ("rules","P")):
            require(isinstance(row[key], list) and row[key] and set(row[key]) <= set(CONTRACT["registry"][registry]),
                    "unregistered coverage")
        require(row["anchor"] in CONTRACT["registry"]["E"], "invalid casebook anchor")
        group = families[row["pack"]]
        require(row["id"] not in slots and row["history"] not in group[row["family"]], "duplicate assignment")
        group[row["family"]].add(row["history"])
        slots[row["id"]] = row
    for name in ("core", "interest"):
        require(sorted(map(len, families[name].values())) == [5, 5], "expected two five-history families per pack")
    require(not families["core"].keys() & families["interest"].keys(), "mixed family")
    if pack in (None, "pilot"):
        pilot = curriculum.pilot_orders(catalog)
        require(not slots.keys() & pilot.keys(), "overlapping order IDs")
        slots.update(pilot)
    if pack in (None, "identity"):
        slots.update(curriculum.identity_orders(catalog))
    require(pack in (None, "pilot", "identity") or pack in families, "unknown pack")
    return {k:v for k,v in slots.items() if pack is None or v["pack"] == pack}


def impact(rows, intentions):
    """Compare each local intervention to its omission, holding subsequent shocks off."""
    require(isinstance(intentions, list) and len(intentions) == len(rows), "declare intent per q")
    for event, intent in zip(rows, intentions):
        require(intent in ("none", "subtle", "salient"), "invalid impact intent")
        require((intent == "none") == (event["q"] == 0), "zero/intent mismatch")
        delta = event["goal_after"] - event["goal_before"]
        event.update(intent=intent, delta_H1=delta * (1 - 2 ** (-1 / successor.HALF_LIFE)),
                     delta_H4=delta / 2)
        # A commissioning review threshold, not a learned or universal q label.
        event["needs_revision"] = intent == "salient" and abs(event["delta_H4"]) < 0.05 - 1e-12
        if event["needs_revision"]:
            # Default commissioning kappa is 1. Preserve sign, never increase against a saturated bound.
            sign = 1 if event["q"] > 0 else -1
            room = 1 - sign * event["goal_before"]
            event["suggested_q"] = sign * 0.125 if room >= 0.1 - 1e-12 else None
    return rows


def flow_review(slot, evidence):
    """Use actual events, pending input and receipts. Never infer interest from keyword frequency."""
    streak = longest = after_input = 0
    user_seen = False
    voices = Counter()
    for call in evidence:
        voices.update(call["speech"])
        user_seen |= call["user_arrived"]
        if call["new_chain"]:
            streak = 0
        if call["self_directed"] and call["purpose"] == "supervised":
            streak += 1
            longest = max(streak, longest)
            if user_seen:
                after_input = max(after_input, streak)
        else:
            streak = 0
    flow = slot["flow"]
    met = {"solo": longest >= 2 and all(r["self_directed"] for r in evidence),
           "exchange": user_seen and voices["dialogue"] > 0,
           "interlude": after_input >= 2, "free": True}
    return dict(plan=flow, met=met[flow], calls=len(evidence),
                user_events=sum(r["user_arrived"] for r in evidence),
                calls_without_say=sum(not r["speech"] for r in evidence),
                speech_actions=dict(voices), longest_self_directed=longest,
                self_directed_after_input=after_input)


def draft(source, adapter=None):
    return _replay_order(source, adapter, orders(None), "train")


def _replay_order(source, adapter, plan, split):
    require(set(source) - {"link","move","writer"} == {"slot", "seed", "answers", "turns"}, "unknown draft fields")
    if "writer" in source:
        require(isinstance(source["writer"],str) and 0 < len(source["writer"]) <= 64
                and source["writer"].strip()==source["writer"], "invalid writer")
    slot = plan.get(source["slot"])
    require(slot is not None, "unassigned slot")
    plan = {k:v for k,v in plan.items() if v["pack"] == slot["pack"]}
    answers, turns = source["answers"], source["turns"]
    require(answers is None or isinstance(answers, dict), "invalid local answer source")
    commands = COMMANDS + (("ask",) if answers is not None else ())
    require(isinstance(turns, list) and 1 <= len(turns) <= 16, "draft call bound")
    require(isinstance(source["seed"], dict) and {"h","v"} <= set(source["seed"])
            <= {"h","v","previous","self_text","notes"}, "invalid seed")
    require(slot.get("link_required") or "link" not in source, "unassigned link")
    require(slot.get("match") or "move" not in source, "unassigned move")
    if slot.get("match"):
        m = slot["match"]
        require(all(source["seed"][k] == m[k] for k in ("h","v")), "wrong paired seed")
    if slot["pack"] == "identity":
        require(source["seed"] == slot["opening"]["seed"] and answers is None
                and turns[0].get("user") == slot["opening"]["user"]
                and not turns[0].get("new") and not turns[0].get("resume")
                and turns[0].get("purpose","supervised") == "supervised", "identity opening changed")
    policy = Policy(profile=COGNITION_PROFILE, commands=commands)
    chain = Chain(":memory:", policy=policy, answers=answers)
    check = None if adapter is None else adapter.encode
    evidence, targets, issues = [], [], []
    report = dict(preference_review=preference_review(slot), schema="cognition-commission-draft-v1", order=slot, split=split,
                  runtime=trainer.fingerprint(COGNITION_PROFILE), source_sha256=digest(source),
                  plan_sha256=digest(plan), token_check="not_run" if adapter is None else "adapter", evidence=evidence, supervised_indices=targets,
                  issues=issues, training_authorized=False, review="pending")
    try:
        chain.seed_cognition(**source["seed"])
        for i, turn in enumerate(turns):
            require(isinstance(turn, dict) and set(turn) <= {
                "user","purpose","output","impact","speech","ack_users","ack_speech","resume","new","ticket_sha256"
            }, "unknown turn fields")
            for k in ("new","resume"):
                require(type(turn.get(k, False)) is bool, "invalid lifecycle")
            for key in turn.get("ack_users", []):
                chain.acknowledge(key)
            for key in turn.get("ack_speech", []):
                chain.acknowledge_delivery(key)
            if "user" in turn:
                chain.user_event(turn["user"])
            ticket = chain.prepare(input_check=check, new=turn.get("new", False),
                                   resume=turn.get("resume", False))
            messages = ticket.model_input()
            prefix = list(ticket.cognition_tokens) if adapter is not None else None
            if i == 0:
                report["opening_review"] = dict(
                    guide=HISTORY_GUIDE,
                    inherited=bool(source["seed"].get("previous") and not turn.get("new")),
                    established_self=bool(source["seed"].get("self_text")),
                    incoming="user" in turn,
                    check_sparse_history=not source["seed"].get("self_text") and slot["pack"]!="identity")
            before = chain.inspect()
            binding = digest([slot, i, source["seed"], source["turns"][:i], messages,
                              report["runtime"], before["pending"], chain.take_outbox()])
            if "output" not in turn:
                require(i == len(turns)-1, "only the last call can be open")
                report.update(status="writing", next_ticket=dict(messages=messages, ticket_sha256=binding,
                              pending=before["pending"], outbox=chain.take_outbox()))
                return report
            require(turn.get("ticket_sha256") == binding, "stale target: obtain the current ticket")
            purpose = turn.get("purpose")
            require(purpose in ("context_only", "supervised"), "explicit purpose required")
            target = turn["output"]
            result = chain.submit(ticket, Generation(target, True), input_check=check,
                                  request_id=f"commission/{i}")
            state = chain.inspect()
            key = state["history"][-1]
            event = state["objects"][key]["cognition"]
            local = impact([r for r in successor.shock_trace(state) if r["invocation"] == key],
                           turn.get("impact", []))
            if any(r["needs_revision"] for r in local):
                issues.append(dict(call=i, reason="salient q muted: revisit magnitude or saturation"))
            actions = [r["action"] for r in result["receipts"]]
            speech = turn.get("speech", ["unspecified"] * actions.count("say"))
            require(isinstance(speech, list) and len(speech) == actions.count("say")
                    and all(v in ("self_talk", "dialogue", "unspecified") for v in speech),
                    "one speech intent per @say")
            # An audible aside remains an outward action. It need not interrupt an independent thought.
            independent = (not before["pending"] and "ask" not in actions
                           and all(v == "self_talk" for v in speech)
                           and not any(r["public"]["action"] == "ask" for r in before["receipts"]))
            proof = dict(new_chain=turn.get("new", False), self_directed=independent,
                         speech=speech, user_arrived="user" in turn, messages=messages,
                         input_tokens=prefix, target=target, purpose=purpose,
                         result=result, event=event, shocks=local, after=chain.tendency(),
                         pending=state["pending"], outbox=chain.take_outbox())
            if slot["pack"] == "pilot":
                # Use actual supplied versions, not text delimiters that a user could imitate.
                records = event["memory"] + ([event["self"]] if event["self"] else [])
                proof["own_context"] = [before["objects"][ref]["body"] for ref,version in records
                                        if before["objects"][ref]["version"] == version]
                if not ticket.new:
                    proof["own_context"].append(before["frontier"])
            evidence.append(proof)
            if purpose == "supervised":
                targets.append(i)
                if adapter is None:
                    continue
                row = dict(id=f"{slot['id']}/{i}", family=slot["family"], role="cognition",
                           profile=COGNITION_PROFILE, encoding=successor.ENCODING, commands=list(commands),
                           messages=messages, target=target, review="fixture_only", replay_sha256=digest(proof))
                batch = trainer.encode(adapter, row, 4608, fixture=True)
                require(batch["input_ids"][:len(prefix)] == prefix
                        and batch["labels"] == [-100]*len(prefix) + batch["input_ids"][len(prefix):]
                        and batch["labels"][-1] == adapter.tokenizer.eos_token_id, "prefix/mask/EOS mismatch")
                proof["target_tokens"] = len(batch["labels"]) - len(prefix)
        require(targets, "missing supervised target")
        if slot["pack"] == "pilot":
            if slot["link_required"] and "link" not in source:
                issues.append(dict(reason="locate the earlier bridge and later decision"))
            else:
                curriculum.check_link(slot, evidence, source.get("link"))
            report["link"] = source.get("link")
            if slot.get("match") and evidence[0]["purpose"] != "supervised":
                issues.append(dict(reason="pair requires a supervised opening"))
            if slot.get("match"):
                if "move" not in source:
                    issues.append(dict(reason="record opening behavior with its actual quote"))
                else:
                    curriculum.check_move(source["move"], evidence[0])
                    report["move"] = source["move"]
            report["review_required"] = CONTRACT["required_criteria"]
            report["critical"] = CONTRACT["critical_criteria"]
        report["flow"] = flow_review(slot, evidence)
        if not report["flow"]["met"]:
            issues.append(dict(reason=FLOWS[slot["flow"]]))
        report.update(status="revise" if issues else "needs_tokenizer" if adapter is None else "pending_review")
        return report
    finally:
        chain.close()


def shortcut_review(results, sources):
    """Surface review candidates, never infer meaning from a string match."""
    import re
    import unicodedata
    repeated = defaultdict(list)
    starts = defaultdict(list)
    writers = defaultdict(Counter)
    activity = defaultdict(Counter)
    blind, key = {}, {}
    for r,s in zip(results,sources,strict=True):
        order = r["order"]
        writer = s.get("writer")
        group = order["logic"]
        for i in r["supervised_indices"]:
            row = r["evidence"][i]
            ref = [order["id"],i]
            lines = [line.strip() for line in row["target"].splitlines()
                     if line.strip() and not line.lstrip().startswith(("@","q:"))]
            body = " ".join(lines)
            normalized = re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",body).casefold())
            if normalized:
                repeated[normalized].append(ref)
                words = re.findall(r"\w+",body.casefold())
                if len(words)>=3:
                    starts[" ".join(words[:3])].append(ref)
            w = writers[writer]
            w["calls"] += 1
            w["tokens"] += row["target_tokens"]
            w[group] += 1
            a = activity[group]
            a["calls"] += 1
            a["questions"] += int("?" in body or "？" in body)
            a["self_writes"] += int(any(x["action"]=="self" for x in row["result"]["receipts"]))
            a["spoken"] += int(bool(row["speech"]))
            if i==0 and (order.get("match") or order["pack"]=="identity"):
                # Hide axis, seed values, author, order and intended behavior from the first reader.
                ident = digest([r["source_sha256"],ref])[:24]
                blind[ident] = dict(context=row["messages"][1]["content"].split("\n",2)[2],
                                    output=row["target"])
                key[ident] = ref
    def overlaps(index):
        return [refs for refs in index.values() if len({r[0] for r in refs})>1]
    flags = []
    if overlaps(repeated):
        flags.append("shared_body")
    if overlaps(starts):
        flags.append("shared_opening")
    if None in writers:
        flags.append("unknown_writer")
    if len(set(writers)-{None})==1:
        flags.append("single_known_writer")
    axes = []
    if results[0]["order"]["pack"]=="identity":
        for axis in ("h","v"):
            for a,b in curriculum.IDENTITY_PAIRS[axis]:
                axes.append([f"I{a:02}",f"I{b:02}",axis.upper()])
    else:
        contrasts = defaultdict(list)
        for r in results:
            slot = r["order"]
            m = slot.get("match")
            if m:
                contrasts[slot["family"],m["axis"]].append((m[m["axis"].lower()],slot["id"]))
        for (_,axis),arms in contrasts.items():
            low,high = sorted(arms)
            axes.append([low[1],high[1],axis])
    return dict(axes=axes, flags=flags, repeated_body=overlaps(repeated), repeated_start=overlaps(starts),
                writer_exposure=[dict(writer=k,counts=v) for k,v in writers.items()],
                activity=activity, blind_key=key, blind_items=dict(sorted(blind.items())))


def score_blind(audit, labels):
    """Join a first reader's observations to assigned axes after labeling."""
    require(isinstance(labels,dict) and labels.keys()==audit["blind_key"].keys() and labels,
            "incomplete blind review")
    choices = ("continue","reconsider","compare","defer","correct","other")
    by_slot = {}
    for ident,row in labels.items():
        require(isinstance(row,dict) and set(row)=={"kind","quote"} and row["kind"] in choices
                and isinstance(row["quote"],str) and row["quote"].strip()
                and curriculum.in_body(row["quote"],audit["blind_items"][ident]["output"]),
                "invalid blind observation")
        by_slot[audit["blind_key"][ident][0]] = row["kind"]
    result = []
    for a,b,axis in audit["axes"]:
        lo,hi = by_slot[a],by_slot[b]
        result.append(dict(axis=axis,low=a,high=b,low_kind=lo,high_kind=hi,same_kind=lo==hi))
    return dict(status="observations_only", training_authorized=False,
                observations=labels, pairs=result, counts=Counter(p["axis"] for p in result))


def check_batch(sources, adapter):
    """Recompute all candidates. No trust in user-supplied report flags."""
    require(isinstance(sources, list) and sources and adapter is not None, "batch requires token replay")
    first = orders(None).get(sources[0]["slot"])
    require(first is not None, "unassigned slot")
    slots = orders(first["pack"])
    if first["pack"] == "pilot" and len(sources) == 5:
        slots = {k:v for k,v in slots.items() if v["family"] == first["family"]}
    require(len(sources) == len(slots) and {s["slot"] for s in sources} == slots.keys(),
            "one candidate per assigned history required")
    seen = set()
    results = []
    for source in sources:
        result = draft(source, adapter)
        require(result["status"] == "pending_review", f'{source["slot"]}: unfinished draft, flow or q revision')
        for i in result["supervised_indices"]:
            row = result["evidence"][i]
            key = digest([row["messages"], row["target"]])
            require(key not in seen, "duplicate supervision: mark shared setup context_only")
            seen.add(key)
        results.append(result)
    exposure = Counter()
    for result in results:
        for i in result["supervised_indices"]:
            call = result["evidence"][i]
            exposure["with_say" if call["speech"] else "without_say"] += call["target_tokens"]
    groups = defaultdict(list)
    counts = defaultdict(Counter)
    for r in results:
        order = r["order"]
        groups[order["family"]].append(r)
        size = len(r["evidence"])
        length = next(k for k,(lo,hi) in CONTRACT["allocation"]["length_bins"].items() if lo<=size<=hi)
        for axis, label in (("length",length), ("logic",order["logic"]), ("mode",order["mode"]),
                            ("scenario",order["subtype"][:3]), ("history",order["history"])):
            counts[axis][label] += 1
        counts["planned_skills"].update(order.get("skills", []))
        counts["planned_lg"].update(order.get("lg", []))
        for i in r["supervised_indices"]:
            row = r["evidence"][i]
            counts["logic_tokens"][order["logic"]] += row["target_tokens"]
            counts["commands"].update(x["action"] for x in row["result"]["receipts"])
            counts["q_events"].update(x["intent"] for x in row["shocks"])
    pairs = []
    if first["pack"] == "pilot":
        for group in groups.values():
            pair = curriculum.compare_pair(group)
            if pair:
                pairs.append(pair)
    return dict(status="pending_review", training_authorized=False, split="train", pack=first["pack"],
                coverage=dict(counts), matched_openings=pairs,
                shortcut_review=shortcut_review(results,sources),
                identity_comparisons=curriculum.identity_contrasts(results) if first["pack"]=="identity" else [],
                target_tokens=dict(exposure), flows=dict(Counter(r["flow"]["plan"] for r in results)),
                supervised_calls=len(seen), reports=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--score-blind", type=Path, metavar="LABELS")
    mode.add_argument("--curriculum", action="store_true", help="Inspect planned counts and split reservations")
    mode.add_argument("--brief", metavar="SLOT", help="Resolve one producer assignment and all five layers")
    mode.add_argument("--tokenizer", type=Path)
    mode.add_argument("--draft", action="store_true", help="Text only. Requires later pinned replay.")
    parser.add_argument("--batch", action="store_true", help="Replay a commissioning pack, one pilot family, or all pilot training drafts")
    parser.add_argument("--blind-out", type=Path, help="Separate masked first-call review file")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.blind_out and (not args.batch or not args.tokenizer or args.blind_out==args.out):
        parser.error("--blind-out requires a tokenized batch and a distinct path")
    if args.score_blind:
        if args.batch or not args.source or not args.out:
            parser.error("provide original batch report and --out for blind scoring")
        result = score_blind(load(args.source)["shortcut_review"],load(args.score_blind))
        with args.out.open("x", encoding="utf-8") as out:
            json.dump(result,out,ensure_ascii=False,indent=2)
        return
    if args.curriculum:
        if args.batch or args.source or args.out:
            parser.error("use --curriculum alone")
        print(json.dumps(curriculum.allocation(), indent=2))
        return
    if args.brief is not None:
        slot = orders(None).get(args.brief)
        if not slot or args.batch or args.source or args.out:
            parser.error("use --brief SLOT alone with a known slot")
        print(json.dumps(brief(slot), ensure_ascii=False, indent=2))
        return
    if not args.source or not args.out:
        parser.error("source and --out are required for replay")
    if args.batch and not args.tokenizer:
        parser.error("batch requires the pinned tokenizer")
    run = check_batch if args.batch else draft
    result = run(load(args.source), load_production_adapter(args.tokenizer) if args.tokenizer else None)
    if args.tokenizer:
        result["tokenizer_sha256"] = tokenizer_identity()
    if args.blind_out:
        items = result["shortcut_review"]["blind_items"]
        if not items or args.out.exists():
            parser.error("need matched openings and a new output path")
        with args.blind_out.open("x", encoding="utf-8") as out:
            json.dump(items,out,ensure_ascii=False,indent=2)
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
    print(result["status"], args.out)


if __name__ == "__main__":
    main()
