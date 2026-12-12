"""Bounded cognition-v1 commissioning drafts. No approval, delivery or weight access."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE, require, successor
from training import aram_v2_exp1 as trainer
from training.aram_v2_production import CONTRACT, load, load_production_adapter, tokenizer_identity

PLAN = Path(__file__).resolve().parents[1] / "docs/training/cognition-commission.json"
COMMANDS = successor.note_commands(Policy().commands + ("note",))
SLOT_FIELDS = "id family history subtype mode sequence logic principles rules anchor situation alternative failure".split()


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


def orders():
    from training.aram_v2_pilot import TARGETS
    families = defaultdict(set)
    slots = {}
    catalog = subtypes()
    for row in load(PLAN):
        require(set(row) == set(SLOT_FIELDS), "invalid order fields")
        require(all(isinstance(row[k], str) and row[k].strip() for k in SLOT_FIELDS
                    if k not in ("principles", "rules")), "empty order")
        require(row["subtype"] in catalog, "invalid scenario subtype")
        row["subtype_name"] = catalog[row["subtype"]]
        require(row["sequence"] in TARGETS["chain"] and row["mode"] in TARGETS["activity_mode"]
                and row["logic"] in TARGETS["logical_primary"], "unknown pilot axis")
        for key, registry in (("principles","G"), ("rules","P")):
            require(isinstance(row[key], list) and row[key] and set(row[key]) <= set(CONTRACT["registry"][registry]),
                    "unregistered coverage")
        require(row["anchor"] in CONTRACT["registry"]["E"], "invalid casebook anchor")
        require(row["id"] not in slots and row["history"] not in families[row["family"]], "duplicate assignment")
        families[row["family"]].add(row["history"])
        slots[row["id"]] = row
    require(sorted(map(len, families.values())) == [5, 5], "commissioning requires two five-history families")
    return slots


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


def draft(source, adapter=None):
    require(set(source) == {"slot", "seed", "answers", "turns"}, "unknown draft fields")
    plan = orders()
    slot = plan.get(source["slot"])
    require(slot is not None, "unassigned slot")
    answers, turns = source["answers"], source["turns"]
    require(answers is None or isinstance(answers, dict), "invalid local answer source")
    commands = COMMANDS + (("ask",) if answers is not None else ())
    require(isinstance(turns, list) and 1 <= len(turns) <= 16, "draft call bound")
    require(isinstance(source["seed"], dict) and {"h","v"} <= set(source["seed"])
            <= {"h","v","previous","self_text","notes"}, "invalid seed")
    policy = Policy(profile=COGNITION_PROFILE, commands=commands)
    chain = Chain(":memory:", policy=policy, answers=answers)
    check = None if adapter is None else adapter.encode
    evidence, targets, issues = [], [], []
    report = dict(schema="cognition-commission-draft-v1", order=slot, split="train",
                  runtime=trainer.fingerprint(COGNITION_PROFILE), source_sha256=digest(source),
                  plan_sha256=digest(plan), token_check="not_run" if adapter is None else "adapter", evidence=evidence, supervised_indices=targets,
                  issues=issues, training_authorized=False, review="pending")
    try:
        chain.seed_cognition(**source["seed"])
        for i, turn in enumerate(turns):
            require(isinstance(turn, dict) and set(turn) <= {
                "user","purpose","output","impact","ack_users","ack_speech","resume","new","ticket_sha256"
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
            proof = dict(messages=messages, input_tokens=prefix, target=target, purpose=purpose,
                         result=result, event=event, shocks=local, after=chain.tendency(),
                         pending=state["pending"], outbox=chain.take_outbox())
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
        report.update(status="revise" if issues else "needs_tokenizer" if adapter is None else "pending_review")
        return report
    finally:
        chain.close()


def check_batch(sources, adapter):
    """Recompute all candidates. No trust in user-supplied report flags."""
    slots = orders()
    require(len(sources) == len(slots) and {s["slot"] for s in sources} == slots.keys(),
            "one candidate per assigned history required")
    seen = set()
    results = []
    for source in sources:
        result = draft(source, adapter)
        require(result["status"] == "pending_review", "unfinished draft or q revision")
        for i in result["supervised_indices"]:
            row = result["evidence"][i]
            key = digest([row["messages"], row["target"]])
            require(key not in seen, "duplicate supervision: mark shared setup context_only")
            seen.add(key)
        results.append(result)
    return dict(status="pending_review", training_authorized=False, split="train",
                supervised_calls=len(seen), reports=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--tokenizer", type=Path)
    mode.add_argument("--draft", action="store_true", help="Text only. Requires later pinned replay.")
    parser.add_argument("--batch", action="store_true", help="Replay a JSON array of all ten drafts")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.batch and not args.tokenizer:
        parser.error("batch requires the pinned tokenizer")
    run = check_batch if args.batch else draft
    result = run(load(args.source), load_production_adapter(args.tokenizer) if args.tokenizer else None)
    if args.tokenizer:
        result["tokenizer_sha256"] = tokenizer_identity()
    with args.out.open("x", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
    print(result["status"], args.out)


if __name__ == "__main__":
    main()
