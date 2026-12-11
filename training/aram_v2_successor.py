"""Replay bounded cognition-v1 fixtures through the live runtime and SFT encoder."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from aram_chain import COGNITION_PROFILE, Chain, ChainError, Generation, Policy, require, successor
from training.aram_v2_exp1 import encode


def replay_fixture(source, adapter):
    require(source["profile"] == COGNITION_PROFILE, "invalid fixture profile")
    commands = tuple(source["commands"])
    turns = source["turns"]
    require(isinstance(turns, list) and 1 <= len(turns) <= 16, "invalid fixture length")
    policy = Policy(commands=commands, profile=COGNITION_PROFILE)
    rows = []
    with TemporaryDirectory(prefix="aram-cognition-replay-") as temp:
        chain = Chain(Path(temp) / "state.sqlite", policy=policy, answers=source.get("answers"))
        try:
            chain.seed_cognition(**source["seed"])
            for material in source.get("materials", []):
                chain.material(material["title"], material["body"])
            for index, turn in enumerate(turns):
                if turn.get("user") is not None:
                    chain.user_event(turn["user"])
                ticket = chain.prepare(resume=turn.get("resume", False), new=turn.get("new", False),
                                       input_check=adapter.encode)
                target = turn["output"]
                result = chain.submit(ticket, Generation(target, True),
                                      input_check=adapter.encode, request_id=f"fixture/{index}")
                state = chain.inspect()
                event = state["objects"][state["history"][-1]]["cognition"]
                evidence = {
                    "messages": ticket.model_input(), "target": target, "result": result, "event": event,
                    "input_tokens": list(ticket.cognition_tokens),
                }
                digest = sha256(json.dumps(evidence, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
                row = {
                    "id": f"{source['id']}/{index}", "family": source["id"], "replay_sha256": digest,
                    "review": "fixture_only", "role": "cognition", "commands": list(commands),
                    "profile": COGNITION_PROFILE, "encoding": successor.ENCODING,
                    "messages": ticket.model_input(), "target": target,
                }
                require(encode(adapter, row, 4608, fixture=True)["input_ids"][:len(ticket.cognition_tokens)]
                        == list(ticket.cognition_tokens), "replay and trainer input IDs differ")
                rows.append({"row": row, "evidence": evidence})
        finally:
            chain.close()
    return rows


def main():
    from training.aram_v2_production import load, load_production_adapter

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--tokenizer", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = replay_fixture(load(args.fixture), load_production_adapter(args.tokenizer))
    except (ChainError, OSError, TypeError, ValueError, KeyError) as exc:
        parser.exit(2, f"Aram replay: {exc}\n")
    print(json.dumps({"profile": COGNITION_PROFILE, "training_authorized": False, "rows": result},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
