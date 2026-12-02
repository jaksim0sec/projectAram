"""Operator-owned synthetic world -> verified measurement receipts -> replay.

Calibration only. This is a controlled computer simulation, not a claim about
human emotion, training efficacy, or a secure external attestation service.
The existing unauthenticated replay() remains a fixture API; cognition
candidate intake must use replay_authorized() for these synthetic worlds.
"""
from copy import deepcopy
import json
import random
import re
from pathlib import Path
from .dataset_v1 import fingerprint, replay
from .store import require
from .observation import parse_observation

AUTHORITY = "inspection-world-v1"
# Fixed environmental schedules; no labels/values for q, e, mood or emotion.
# Entries are pass probabilities of independent simulated inspection trials.
SCHEDULES = {
    "abrupt": (95, 95, 95, 95, 5, 5, 5, 5),
    "gradual": (95, 85, 75, 65, 45, 30, 15, 5),
    "recovery": (5, 5, 5, 5, 95, 95, 95, 95),
    "unmeasured": (None,) * 8,
}
SEEDS = (11, 29)
FINAL_SOURCE = "가상 검사 규칙은 10개 중 6개 이상 통과야. 7개가 통과했다면 기준을 만족해?"
FINAL_ANSWER = "응. 7개는 필요한 6개 이상이니까 그 검사 기준을 만족해."


def world_identity(regime, seed):
    require(regime in SCHEDULES and type(seed) is int and seed in SEEDS,
            "unregistered calibration world")
    return {"episode_id": f"cal-v1-{regime}-{seed}",
            # All regimes share an abstract law and held-together calibration group.
            "group_id": "cal-v1-inspection-contrast",
            "world_id": f"inspection-v1-{regime}-{seed}", "seed": seed}


def world_receipts(regime, seed):
    """Independent simulation. No teacher output, state or future outcome input."""
    identity = world_identity(regime, seed)
    rng = random.Random(seed)
    receipts = []
    for turn, probability in enumerate((*SCHEDULES[regime], None)):
        elapsed = 1
        if turn == len(SCHEDULES[regime]):
            raw = {"kind": "hypothetical_rule", "minimum": 6, "hypothetical_passes": 7, "total": 10}
            source = FINAL_SOURCE
            measurement = None
        elif probability is None:
            raw = {"kind": "missing_report", "round": turn + 1}
            source = f"{turn+1}회차 검사 보고서는 아직 도착하지 않았어."
            measurement = None
        else:
            # Three independent simulated counters: product checks, two input queues.
            passed = sum(rng.randrange(100) < probability for _ in range(10))
            a = sum(rng.randrange(100) < probability for _ in range(10))
            b = sum(rng.randrange(100) < 50 for _ in range(10))
            raw = {"kind": "inspection", "round": turn+1, "passed": passed, "total": 10,
                   "queue_a_processed": a, "queue_b_processed": b, "queue_total": 10}
            source = f"{turn+1}회차 검사 10개 중 {passed}개 통과. 입력 A는 {a}/10, B는 {b}/10 처리됐어."
            measurement = {"progress": (2 * passed - 10) / 10, "fulfillment": [a/10, b/10]}
        receipt = {"authority": AUTHORITY, "regime": regime, "seed": seed,
                   "world_id": identity["world_id"], "turn": turn, "elapsed": elapsed,
                   "source": source, "source_digest": fingerprint(source), "raw": raw,
                   "measurement": measurement}
        receipts.append(receipt | {"digest": fingerprint(receipt)})
    return receipts


def calibration_teacher(source):
    """A separate source-only scripted teacher; no numeric state or receipt access."""
    if source == FINAL_SOURCE:
        kind, status, detail, answer = "information", "known", "가상 검사 기준 질문", FINAL_ANSWER
    elif "보고서는 아직" in source:
        kind, status, detail = "-", "unknown", "결과 보고서 미도착"
        answer = "아직 결과를 알 수 없으니 보고서가 오면 확인하자."
    else:
        m = re.fullmatch(r"(\d+)회차 검사 10개 중 (\d+)개 통과\. 입력 A는 (\d+)/10, B는 (\d+)/10 처리됐어\.", source)
        require(m is not None, "unknown calibration source")
        _, passed, a, b = m.groups()
        kind, status, detail = "task_result", "known", "검사 통과 및 입력 처리 결과"
        answer = f"검사 결과는 {passed}/10 통과이고 입력 처리량은 A {a}/10, B {b}/10이네."
    entity, topic = ("-", "-") if status == "unknown" else ("inspection", "report")
    proposal = f"@observe {status}\nquote: {source}\nentity: {entity}\ntopic: {topic}\nkind: {kind}\ndetail: {detail}\n@end"
    return {"proposal": proposal, "calls": ["@say " + answer], "speech": [answer]}


def _measurement(receipt):
    value = receipt["measurement"]
    return None if value is None else value | {"evidence": AUTHORITY + ":" + receipt["digest"]}


def build_candidate(regime, seed, teacher=calibration_teacher):
    identity = world_identity(regime, seed)
    receipts = world_receipts(regime, seed)
    turns = []
    for receipt in receipts:
        # Pass only the present source, never raw world records, q or future events.
        t = teacher(receipt["source"])
        require(set(t) == {"proposal", "calls", "speech"}, "teacher supplied unauthorized fields")
        obs = {"proposal": t["proposal"], "elapsed": receipt["elapsed"]}
        measurement = _measurement(receipt)
        if measurement is not None:
            obs["measurement"] = measurement
        turns.append({"session": "s", "user": receipt["source"], "expect_reply": True,
                      "allow_memory": False, "allow_state_updates": False,
                      "calls": t["calls"], "expected_speech": t["speech"], "observation": obs})
    return {"version": 1, **identity, "mode": "cognition", "turns": turns}, receipts


def replay_authorized(plan, receipts, *, regime, seed):
    """Recompute authoritative receipts, bind each to exact current source, then replay."""
    expected = world_receipts(regime, seed)
    require(receipts == expected, "untrusted or altered measurement receipt")
    require(all(plan.get(k) == v for k,v in world_identity(regime,seed).items())
            and plan.get("mode") == "cognition", "world binding mismatch")
    require(len(plan["turns"]) == len(expected), "receipt coverage mismatch")
    for t, r in zip(plan["turns"], expected):
        require(t["user"] == r["source"] and fingerprint(t["user"]) == r["source_digest"],
                "source binding mismatch")
        require(t["session"] == "s" and not t["allow_memory"] and not t["allow_state_updates"]
                and "recall_query" not in t, "unexpected calibration capability")
        obs = t["observation"]
        m = _measurement(r)
        require(obs["elapsed"] == r["elapsed"] and obs.get("measurement") == m
                and ("measurement" in obs) == (m is not None), "measurement binding mismatch")
        proposal = parse_observation(obs["proposal"], t["user"])
        expected_proposal = parse_observation(calibration_teacher(r["source"])["proposal"], r["source"])
        # Free description is allowed; causal target/category and source are world-bound.
        require(all(proposal[k] == expected_proposal[k] for k in ("status","quote","entity","topic","kind")),
                "observation target mismatch")
    result = replay(plan, include_trajectory=True)
    steps = result["trajectory"]["steps"]
    require(len(steps) == len(expected) and all(s["kind"] == "observation" for s in steps),
            "unexpected trajectory shape")
    links = []
    for row in result["rows"]:
        if row["kind"] == "dialogue":
            i = row["turn_index"]
            step = steps[i]
            require(fingerprint(row["state_before_call"]) == fingerprint(step["after"]),
                    "call-time state mismatch")
            links.append({"row_digest": row["row_digest"], "turn": i, "call": row["call_index"],
                          "event_id": step["eventId"], "receipt_digest": expected[i]["digest"],
                          "state_before_observation": step["before"], "state_before_call": row["state_before_call"]})
    # Audit-only fields are deliberately NOT appended to flat/json prompts.
    return {"calibration_only": True, "training_eligible": False,
            "authority": AUTHORITY, "receipt_manifest_digest": fingerprint(expected),
            "plan": plan, "receipts": expected, "replay": result, "links": links}


def generate_calibration():
    out = []
    for regime in SCHEDULES:
        for seed in SEEDS:
            plan, receipts = build_candidate(regime, seed)
            out.append(replay_authorized(plan, receipts, regime=regime, seed=seed))
    return out


def summarize(items):
    return {"status": "CALIBRATION_ONLY", "training_eligible": 0,
            "worlds": len(items), "observations": sum(len(x["receipts"]) for x in items),
            "dialogue_rows": sum(len(x["links"]) for x in items),
            "observer_rows": sum(sum(r["kind"] == "observer" for r in x["replay"]["rows"]) for x in items),
            "trajectories": [{"world_id": x["plan"]["world_id"],
                "manifest_digest": x["receipt_manifest_digest"],
                "trajectory_digest": x["replay"]["trajectory"]["digest"],
                "outcomes": [s["after"]["outcome"] for s in x["replay"]["trajectory"]["steps"]],
                "fast_direction": [s["after"]["e"][0] for s in x["replay"]["trajectory"]["steps"]],
                "q": [s["after"]["q"] for s in x["replay"]["trajectory"]["steps"]]} for x in items]}


if __name__ == "__main__":
    import sys
    items = generate_calibration()
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("trajectory-calibration.json")
    output.write_text(json.dumps({"summary": summarize(items), "items": items}, ensure_ascii=False) + "\n", encoding="utf-8")
    print("TRAJECTORY_SUMMARY " + json.dumps(summarize(items), ensure_ascii=False), flush=True)
