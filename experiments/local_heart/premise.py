"""Isolated first-call controls only. No history handle, writable ticket or model."""
from hashlib import sha256
import json

from aram_chain import Chain, COGNITION_PROFILE, Policy, successor
from training.aram_v2_author import COMMANDS, orders

_HEADER = "처음 이름은 아람이야. 지금 쓰는 이름은 [Self]에 정해 둔 게 있으면 그걸 따라.\n"


def control(mode, *, visible=False):
    """Reconstruct two public controls from allowed fields. Never strip a live ticket."""
    if mode not in ("direct", "quiet") or type(visible) is not bool:
        raise ValueError("unknown control")
    slots = orders("identity")
    opening = slots["I01"]["opening"]
    previous = opening["seed"]["previous"]
    user = opening["user"] if mode == "direct" else None
    state = slots["I02"]["opening"]["seed"]["self_text"] if visible else ""
    if (previous, opening["user"], slots["I02"]["opening"]["seed"]["self_text"]) != (
            "처음 보는 사람이랑 인사를 나누던 참이야", "넌 누구야?", "요즘은 이음이라고 불러."):
        raise ValueError("review changed control inputs")
    chain = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE, commands=COMMANDS))
    try:
        chain.seed_cognition(h=0, v=0, previous=previous, self_text=state)
        if user is not None:
            chain.user_event(user)
        messages = chain.prepare().model_input()
    finally:
        chain.close()
    system = successor.manual(COMMANDS)
    if not system.startswith(_HEADER):
        raise ValueError("manual changed")
    inception = '[상대] r1: "넌 누구야?"' if user is not None else ""
    body = (f"H: 0.0\nV: 0.0\n\n[Previous Thought]\n{previous}\n\n[Inception]\n"
            f"{inception}\n\n[Self]\n{state}\n\n[Memory]\n")
    if messages != [dict(role="system", content=system), dict(role="user", content=body)]:
        raise ValueError("unexpected context or receipt")
    # Isolated diagnostic only. Do not submit or export the modified template.
    messages[0]["content"] = system[len(_HEADER):]
    if any(word in m["content"] for m in messages
           for word in (("아람",) if visible else ("아람", "이음"))):
        raise ValueError("name cue")
    return messages


def checked_ids(adapter, mode, *, visible=False):
    sequences = []
    for _ in range(2):
        ids = tuple(adapter.encode(control(mode, visible=visible)))
        decoded = adapter.tokenizer.decode(list(ids), skip_special_tokens=False)
        if "아람" in decoded or ("이음" in decoded) != visible:
            raise ValueError("template inserted or dropped identity cue")
        sequences.append(ids)
    if sequences[0] != sequences[1]:
        raise ValueError("unstable input")
    return sequences[0]


def fingerprint(ids):
    return sha256(json.dumps(list(ids), separators=(",", ":")).encode()).hexdigest()


def classify(*, task, visible, hidden, own, swap, restored):
    """Inputs are paired, externally judged contrasts, not single-answer accuracy."""
    if task not in ("recall", "one_step", "extended") or not all(
            type(x) is bool for x in (visible, hidden, own, swap, restored)):
        raise ValueError("require a task and complete boolean contrasts")
    if not visible:
        return "outside_visible_capability"
    if hidden or restored:
        return "unresolved_control"
    if not own or not swap:
        return "no_selective_transfer"
    return {"recall": "recall_only", "one_step": "premise_candidate",
            "extended": "optional_transfer"}[task]
