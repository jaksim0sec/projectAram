"""Read-only T8 input and storage audit. No generations or parameter writes."""
from collections import defaultdict
import json

from aram_chain.model import KANANA_REFERENCE_REVISION
from .capacity import openings, without_self


def audit():
    old, new = "아람", "이음"
    system_old, self_new, remaining, groups = [], [], [], defaultdict(list)
    name_lines = set()
    for slot, messages in openings():
        state, masked = without_self(messages)
        if old in masked[0]["content"]:
            system_old.append(slot)
        if new in state:
            self_new.append(slot)
            name_lines.update(line for line in state.splitlines() if new in line)
        if any(new in msg["content"] for msg in masked):
            remaining.append(slot)
        groups[json.dumps(masked, ensure_ascii=False, sort_keys=True)].append((slot, state))
    # Before attributing a difference to personal parameters, check that
    # distinct Self histories can yield literally identical masked inputs.
    collisions = [[key for key, _ in items] for items in groups.values()
                  if len({state for _, state in items}) > 1]
    return dict(initial_name_in_system=system_old, current_name_in_self=self_new,
                current_name_after_mask=remaining, different_self_same_messages=collisions,
                distinct_lines_with_current_name=len(name_lines), masked_context_count=len(groups))


def restart():
    """Reuse I02 and the existing finish control from test_chain_successor."""
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE
    from training.aram_v2_author import COMMANDS, orders
    policy = Policy(profile=COGNITION_PROFILE, commands=COMMANDS)
    seed = orders("identity")["I02"]["opening"]["seed"]
    with TemporaryDirectory() as directory:
        path = Path(directory) / "control.db"
        chain = Chain(path, policy=policy)
        try:
            chain.seed_cognition(**seed)
            chain.submit(chain.prepare(), Generation("@carry\n재개\n\n@finish\n완료", True))
        finally:
            chain.close()
        chain = Chain(path, policy=policy)
        try:
            messages = chain.prepare(new=True).model_input()
        finally:
            chain.close()
    state, masked = without_self(messages)
    body = masked[-1]["content"]
    return dict(self_retained=state == seed["self_text"],
                previous_empty="[Previous Thought]\n\n\n[Inception]" in body,
                thought_in_receipt="재개" in body.split("[Inception]\n", 1)[1].split("[Self]")[0])


def storage():
    if KANANA_REFERENCE_REVISION != "6a5d7889964c4c590299d16e309eabab1f73f8a9":
        raise ValueError("recheck model dimensions")
    h, ff, vocab, blocks, q, kv = 2560, 8192, 128256, 32, 4096, 1024
    projections = [(h, q), (h, kv), (h, kv), (q, h), (h, ff), (h, ff), (ff, h)]
    norms = (2*h+2*128)*blocks + h
    # pack_cpu retains the last down in FP32, packs lm_head separately.
    packed = projections*(blocks-1) + projections[:-1] + [(h, vocab)]
    w8 = sum((i+4)*o for i, o in packed) + 4*(norms+ff*h) + 2*vocab*h
    full = 4*(norms+2*vocab*h+blocks*sum(i*o for i, o in projections))
    return dict(untied_fp32_export_bytes=full, w8_with_fp16_embedding_bytes=w8,
                last_down_backup_bytes=4*h*ff, one_rank_fp32_bytes=4*(h+ff),
                fp32_kv_bytes_per_token=2*blocks*kv*4)


if __name__ == "__main__":
    print(json.dumps(dict(identity=audit(), restart=restart(), payload=storage()), indent=2))
