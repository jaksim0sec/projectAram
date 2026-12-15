"""CPU contract check. Run python -m training.test_aram_carry_credit DIR/train.jsonl."""
from pathlib import Path
from types import SimpleNamespace
import sys
import torch
from .aram_carry_credit import prepare, scorer, CUTS, fit_inputs


class ByteAdapter:
    # Split Korean characters across tokens to exercise partial UTF-8 boundaries.
    eos_token_id = 256

    def __init__(self):
        self.tokenizer = self

    def decode(self, ids, **kwargs):
        return bytes(ids).decode(errors="replace")

    def encode_completion(self, messages, target, limit):
        prefix = list(messages[1]["content"].encode())
        tail = list(target.encode()) + [256]
        return dict(input_ids=prefix+tail, labels=[-100]*len(prefix)+tail,
                    attention_mask=[1]*(len(prefix)+len(tail)))


class Tiny(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = torch.nn.Embedding(257, 8)
        self.head = torch.nn.Linear(8, 257)

    def get_input_embeddings(self):
        return self.emb

    def forward(self, input_ids, **kwargs):
        x = self.emb(input_ids)
        return SimpleNamespace(logits=self.head(x.cumsum(1)/100))


def check(raw):
    torch.manual_seed(12)
    torch.set_num_threads(1)
    adapter = ByteAdapter()
    model = Tiny()
    def run(score):
        return prepare(raw, adapter, 10000, score)
    baseline, base_id, _ = run(lambda _: 1.)
    assert len(baseline) == 232
    values = iter([1., 2.]*4)
    train, ident, _ = run(lambda _: next(values))
    assert train[:232] == baseline and len(train) == 236 and ident != base_id
    scores = iter([2., 1.]*4)
    assert run(lambda _: next(scores))[1] == base_id
    for row, text in zip(train[232:], CUTS.values(), strict=True):
        labels = torch.tensor(row["labels"])
        assert adapter.decode(labels[labels >= 0].tolist()) == text
        assert labels[-1] == -100 and len(labels) == len(row["input_ids"])
        logits = model(torch.tensor([row["input_ids"]])).logits[0, :-1]
        logits.retain_grad()
        model.zero_grad()
        torch.nn.functional.cross_entropy(logits, labels[1:]).backward()
        assert torch.equal(logits.grad.abs().sum(-1) > 0, labels[1:] != -100)
        assert model.head.weight.grad.norm() > 0
    model.zero_grad()
    rows, key, report = run(scorer(model))
    assert model.training and all(p.grad is None for p in model.parameters())
    assert len(rows) == 232 + sum(x["extra"] for x in report.values())
    dataset, resumed, metadata = fit_inputs(raw, adapter, 10000, model, {"seed": 12}, {})
    assert resumed == {"seed": 12, **key}
    assert metadata["carry_credit_v1"]["scores"] == report
    assert len(dataset) == len(rows) and dataset[-1] == rows[-1]
    for data, score in [(raw+b" ", 1.), (raw, float("nan"))]:
        try:
            prepare(data, adapter, 10000, lambda _: score)
        except ValueError:
            continue
        raise AssertionError("Unsafe input accepted")
    print("PASS: adjacency, ablation, causal masks, gradients, plan identity, rejection")


if __name__ == "__main__":
    check(Path(sys.argv[1]).read_bytes())
