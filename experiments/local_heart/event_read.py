"""Read one existing Self replacement. Never emit a personal weight update."""
import json
from pathlib import Path


def revision(state):
    """Trusted replay snapshot only. Require the latest generation to be the writer."""
    objects = state["objects"]
    docs = [o for o in objects.values() if o["kind"] == "self_document" and o["active"]]
    if not docs or not state["history"]:
        return None
    if len(docs) != 1:
        raise ValueError("ambiguous version")
    doc = docs[0]
    event = state["history"][-1]
    if (doc["origin"], doc["status"]) != ("aram", "authored") or event not in doc["basis"]:
        return None
    if objects[event]["kind"] != "generation" or event not in doc["parents"]:
        raise ValueError("broken writer link")
    key = doc.get("previous_self")
    if key is None:
        return None  # No matched predecessor for this diagnostic.
    old = objects[key]
    if (key not in doc["parents"] or old["kind"] != "self_document" or old["active"]
            or old["version"] + 1 != doc["version"]):
        raise ValueError("broken prior version")
    if old["body"] == doc["body"]:
        return None
    return old["body"], doc["body"]


def read_change(model, encode, pair):
    """Matched boundary contrast at each SwiGLU output. Scratch CPU features only."""
    import torch
    if model.training:
        raise ValueError("evaluation mode required")
    rows = [list(encode(body)) for body in pair]
    if len(rows) != 2 or not rows[0] or len(rows[0]) != len(rows[1]) or rows[0] == rows[1]:
        raise ValueError("unmatched or collapsed inputs")
    if rows[0][-1] != rows[1][-1]:
        raise ValueError("unmatched read position")
    def observe(row):
        values = []
        def capture(module, inputs):
            values.append(inputs[0][0, -1].detach().float().cpu().clone())
        handles = []
        try:
            for layer in model.model.layers:
                handles.append(layer.mlp.down_proj.register_forward_pre_hook(capture))
            with torch.inference_mode():
                model.model(input_ids=torch.tensor([row]), use_cache=False)
        finally:
            for handle in handles:
                handle.remove()
        return torch.stack(values)
    before, after = map(observe, rows)
    return after - before


def inventory():
    from training.aram_v2_author import draft, orders
    path = Path(__file__).resolve().parents[2] / "data/candidates/cognition-v1/A1.json"
    turns = draft(json.loads(path.read_text(encoding="utf8")))["evidence"]
    return dict(identity_openings=len(orders("identity")), a1_turns=len(turns),
                a1_writes=sum(r["action"] == "self" for t in turns
                              for r in t["result"]["receipts"]))


if __name__ == "__main__":
    print(inventory())
