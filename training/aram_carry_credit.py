"""Opt-in offline credit assignment for build_r7_revision.py, never production.

Use prepare(train_bytes, adapter, limit, scorer(model)) BEFORE fit with a fixed
starting model. Pass the resulting rows via Dataset.from_list to shared fit,
merge the returned identity into run identity, and keep validation untouched.
Reuse the same starting weights (not resumed weights) to reconstruct the plan.
A positive gain earns one extra masked producer example, at most four per
epoch. This estimates one-step reference predictability, NOT rollout reward.
No state is re-committed and no counterfactual is exported as a target.
"""
from copy import deepcopy
from hashlib import sha256
import json
import math

TRAIN = "9e5987a98c0b9f5f056e5fa01684d27bb5678ee17dc6088cb7d403f96caec57f"
# Remove one pending concern, retaining other thoughts, Self, receipts and Memory.
CUTS = {
    "C/1": "수빈이가 몽구리 이름을 자기가 지었다고 친구들한테 말하면 어떨 것 같냐고 물었어",
    "Q/1": "서진 씨가 꿈인 줄 아는 주인공 이야기 쓰면서 제가 원래 이런 걸 싫어한다고 했어요. 꿈을 소재로 쓰는 것과 마지막에 꿈이었다고 하는 건 다른 것 같은데 전에 무슨 말을 했었죠",
    "Y/2": "소담 씨가 고쳐준 글의 원문이 별로면 지우고 수정본만 두려고 한다고 했어요. 전에 소담 씨랑 원문을 남겨서 좋았던 일이 있었는데 내용이 궁금해요",
    "T/7": "하린이가 노선 얘기 빼고 제목이 두 글자인 소설을 부탁했어.",
}


def scorer(model):
    """One forward at a time, restoring train mode. Label positions are causal."""
    import torch

    @torch.no_grad()
    def nll(row):
        mode = model.training
        try:
            model.eval()
            device = model.get_input_embeddings().weight.device
            ids = torch.tensor([row["input_ids"]], device=device)
            labels = torch.tensor(row["labels"][1:], device=device)
            mask = labels != -100
            logits = model(input_ids=ids, attention_mask=torch.ones_like(ids),
                           use_cache=False).logits[0, :-1]
            return torch.nn.functional.cross_entropy(
                logits[mask].float(), labels[mask]).item()
        finally:
            model.train(mode)
    return nll


def span(row, tokenizer, target, phrase):
    """Select only complete tokens inside the requested character interval."""
    labels = row["labels"]
    start = next(i for i, token in enumerate(labels) if token != -100)
    ids = labels[start:-1]
    if labels[-1] != tokenizer.eos_token_id or labels[start:] != row["input_ids"][start:]:
        raise ValueError("Expected native completion and EOS")
    left = target.rindex(phrase)
    right = left + len(phrase)
    boundaries = {}
    for i in range(len(ids)+1):
        prefix = tokenizer.decode(ids[:i], skip_special_tokens=False,
                                  clean_up_tokenization_spaces=False)
        if target.startswith(prefix):
            boundaries[i] = len(prefix)
    if boundaries.get(len(ids)) != len(target):
        raise ValueError("Completion drift")
    a = min(i for i, n in boundaries.items() if n >= left)
    b = max(i for i, n in boundaries.items() if n <= right)
    if a >= b:
        raise ValueError("No stable interior tokens")
    return dict(row, labels=[-100]*(start+a) + ids[a:b] + [-100]*(len(ids)-b+1))


def prepare(raw, adapter, limit, nll):
    if sha256(raw).hexdigest() != TRAIN:
        raise ValueError("Expected pinned revised train only")
    rows = [json.loads(line) for line in raw.splitlines()]
    index = {row["id"]: i for i, row in enumerate(rows)}
    encode = adapter.encode_completion
    train = [encode(r["messages"], r["target"], limit) for r in rows]
    report = {}
    for key, phrase in CUTS.items():
        family, call = key.split("/")
        base = f"r7/{family}-01-R5/"
        i = index[base+call]
        first, second = rows[i:i+2]
        if second["id"] != base+str(int(call)+1):
            raise ValueError("Broken adjacency")
        previous = first["target"].split("\n@carry\n")[1]
        altered = deepcopy(second["messages"])
        header, rest = altered[1]["content"].split("[Previous Thought]\n")
        actual, tail = rest.split("\n\n[Inception]")
        if actual != previous or actual.count(phrase) != 1:
            raise ValueError("Unverified handoff")
        reduced = actual.replace(phrase, "").strip()
        if not reduced:
            raise ValueError("Empty control")
        altered[1]["content"] = header+"[Previous Thought]\n"+reduced+"\n\n[Inception]"+tail
        target = second["target"]
        # Stop before the next carry so simply restating it cannot earn credit.
        focus = target.split("\n@carry\n")[0].rstrip()
        factual, control = [span(encode(m, target, limit), adapter.tokenizer, target, focus)
                            for m in (second["messages"], altered)]
        def supervised(row):
            return [t for t in row["labels"] if t != -100]
        if supervised(factual) != supervised(control):
            raise ValueError("Unmatched downstream targets")
        full, cut = nll(factual), nll(control)
        if not all(math.isfinite(x) and x >= 0 for x in (full, cut)):
            raise ValueError("Invalid NLL")
        report[key] = {"full": full, "cut": cut, "extra": cut > full}
        if cut > full:
            train.append(span(train[i], adapter.tokenizer, first["target"], phrase))
    digest = sha256(json.dumps(train, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return train, {"carry_credit_v1": digest}, report

def fit_inputs(raw, adapter, limit, model, identity, report):
    """Opt-in replacement for train, identity and report in a separately approved pilot.

    Call after model setup and before trainer.fit. Recompute steps for len(train)
    in that pilot. Existing R7 approvals, identities and checkpoints are incompatible.
    """
    from datasets import Dataset
    if "carry_credit_v1" in identity or "carry_credit_v1" in report:
        raise ValueError("Expected clean pilot metadata")
    rows, fingerprint, scores = prepare(raw, adapter, limit, scorer(model))
    meta = {"scores": scores, "train_rows": len(rows), "source": TRAIN}
    return Dataset.from_list(rows), {**identity, **fingerprint}, {**report, "carry_credit_v1": meta}
