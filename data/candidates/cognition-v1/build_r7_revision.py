"""Build a review-only candidate. Run from repo root with Python and a NEW output dir.
Example: python data/candidates/cognition-v1/build_r7_revision.py /tmp/aram-review
T only: 7 -> 9 supervised calls. Other 223 rows preserved. The extra delayed
reply is not spontaneous speech. Do not infer transfer from the final private turn.
No change to R7, training defaults, or validation. No tokenizer or training invoked.
"""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from aram_chain import Chain, COGNITION_PROFILE, Generation, Policy, successor

BASE = HERE / "combined-four-theme-r7"
FAMILY = "r7/T-01-R5"


def checked(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Source changed, review required: {path}")
    return raw.decode()


def revise(history):
    seed = history["seed"]
    turns = history["turns"]
    hint = "역 사이에 지름길 넣으면 노선 모양이 달라지는 게 재밌네. 다음에도 이어서 해보고 싶어."
    fact = "역 이름은 열두 개나 냈는데 그땐 어느 역끼리 이을지 안 정했어."
    seed["self_text"] = seed["self_text"].replace(hint, fact)
    turns[5]["output"] = turns[5]["output"].replace(hint, fact)
    # Preserve the original request. Let the unanswered constraint cross the call boundary.
    turns[6]["output"] = """두 글자라니까 달빛부터 떠오르네. 근데 달빛은 너무 많이 봤어
빈달은 어때? 달이 비었으면 원래 그 안에 뭐가 있었는데ㅋㅋ

@carry
하린이가 노선 얘기 빼고 제목이 두 글자인 소설을 부탁했어. 제목은 빈달로 할까. 달 안에 있던 게 어디로 갔길래 비었을까"""
    turns.extend([
        dict(user=None, purpose="supervised", impact=[], output="""아 달 모양 과자 틀처럼 생각하면 되겠다. 달에서 뭘 자꾸 찍어 낸 거야
근데 찍어 내면 틀은 그대로잖아ㅋㅋ 차라리 조금씩 떼서 주자

@say
빈달
매일 밤 할머니는 달을 한 숟갈씩 떠서 내 우유에 타 주셨다. 달이 다 닳은 밤, 나는 빈 숟가락을 들고 마당에 나갔다. 풀잎마다 하얀 우유 한 방울이 맺혀 있었다.

@carry
달을 다 먹고 나면 끝인 줄 알았는데 마지막에 마당에 흩어놨어. 저걸 아침에 누가 제일 먼저 발견할까"""),
        dict(user=None, purpose="supervised", impact=[], output="""우유 배달하러 온 사람이 보면 좀 억울하겠다ㅋㅋ 자기가 흘린 줄 알고
근데 그 사람이 먼저 보는 거랑 애가 먼저 보는 거랑 뒤가 아예 달라지네. 둘 다 할머니한테 가는 걸로 해도 중간이 다를 거 아냐

@carry
같은 마당에서 시작해서 할머니한테 가는 이야기 두 갈래가 생겼어. 중간에 둘이 만나게 하면 서로 뭘 봤다고 할까"""),
    ])


def replay(h, template):
    policy = Policy(profile=COGNITION_PROFILE, commands=successor.note_commands(Policy().commands + ("note",)))
    rows = []
    with tempfile.TemporaryDirectory() as td:
        chain = Chain(Path(td) / "state.sqlite", policy=policy)
        try:
            chain.seed_cognition(**h["seed"])
            for i, turn in enumerate(h["turns"], 1):
                for key in chain.inspect()["pending"]:
                    chain.acknowledge(key)
                for item in chain.take_outbox():
                    if item["status"] == "queued":
                        chain.acknowledge_delivery(item["id"])
                if turn["user"] is not None:
                    chain.user_event(turn["user"])
                ticket = chain.prepare()
                messages = ticket.model_input()
                target = turn["output"]
                chain.submit(ticket, Generation(target, True), request_id=f"revision/{h['id']}/{i}")
                data = json.dumps([h["id"], i, messages, target], sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
                rows.append(dict(template, id=f"{FAMILY}/{i}", messages=messages, target=target,
                                 commands=list(policy.commands), replay_sha256=hashlib.sha256(data).hexdigest()))
        finally:
            chain.close()
    return rows


def build(out):
    source = json.loads(checked(HERE / "r7/A-Y_R7_candidate.json",
        "cb1e77722e7ded65021db5224aaef96094a11451793d9aa66f4e22f5f0c3796c"))
    train = list(map(json.loads, checked(BASE / "train.jsonl",
        "dd81b84e63752896f06103ad19201a2dd90f955865762022dde93f80bbfc07d6").splitlines()))
    validation = checked(BASE / "validation.jsonl",
        "8fc20e65e1647e3e1feb8403d40545fee5e1bad211deec61c2194cd5ab8c76a2")
    h, = [x for x in source["histories"] if "r7/" + x["id"] == FAMILY]
    old = [x for x in train if x["family"] == FAMILY]
    if replay(h, old[0]) != old:
        raise ValueError("Original replay diverged")
    revise(h)
    new = replay(h, old[0])
    if any("다음에도 이어서 해보고 싶어" in x["messages"][1]["content"] for x in new):
        raise ValueError("Seed still gives away interest")
    if "길을 이리저리" not in new[6]["messages"][1]["content"].split("[Self]")[1]:
        raise ValueError("Missing learned preference")
    if "제목이 두 글자인 소설" not in new[7]["messages"][1]["content"].split("[Inception]")[0]:
        raise ValueError("Lost request")
    start = train.index(old[0])
    if train[start:start+7] != old:
        raise ValueError("Family order changed")
    train[start:start+7] = new
    if len({x["id"] for x in train}) != len(train):
        raise ValueError("Duplicate ID")
    val = list(map(json.loads, validation.splitlines()))
    for key in ("messages", "target"):
        if {str(x[key]) for x in train} & {str(x[key]) for x in val}:
            raise ValueError("Validation overlap")
    # Audit the exceptions separately. Never expose these labels in the prompt.
    exceptions = {}
    for row in train:
        if not row["family"].startswith("r7/"):
            continue
        event = row["messages"][1]["content"].split("[Inception]", 1)[1].split("[Self]", 1)[0]
        received = "[상대]" in event
        spoke = "@say" in row["target"].splitlines()
        if received != spoke:
            exceptions[row["id"]] = ("private_on_input" if received else
                "initiative" if row["id"] == "r7/A-01-R5/6" else
                "delayed_reply" if row["id"] in {"r7/C-01-R5/2", "r7/Q-01-R5/2",
                    "r7/Y-01-R5/3", FAMILY + "/8"} else "review")
    out.mkdir(exist_ok=False)
    def dump(x):
        return json.dumps(x, ensure_ascii=False)
    (out / "train.jsonl").write_text("".join(dump(x)+"\n" for x in train), encoding="utf8")
    (out / "validation.jsonl").write_bytes(validation.encode())
    (out / "T-review.json").write_text(dump(h)+"\n", encoding="utf8")
    (out / "speech-review.json").write_text(dump(exceptions)+"\n", encoding="utf8")
    print(f"fixture_only: {len(train)} train, {len(val)} validation. Native token checks pending.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
