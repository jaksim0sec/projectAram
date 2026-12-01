"""Generate synthetic, runtime-replayed SFT seed examples. No real user data or uploads."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch
from uuid import UUID
from .context import ScriptedAdapter
from .loop import Policy, Runtime
from .protocol import messages, parse_turn
from .store import Store, dump

TOPICS = {
    "train": [("도서관", "파란 표지의 책을 골랐어"), ("온실", "작은 화분에 물을 줬어"),
              ("미술관", "종이로 만든 모형을 봤어"), ("수족관", "해파리 전시를 구경했어")],
    "validation": [("박물관", "나무로 만든 배 모형을 봤어"), ("천문대", "달의 분화구를 관찰했어")],
}


class Recorder(ScriptedAdapter):
    def __init__(self, rows, scripts):
        self.rows, self.scripts = rows, iter(scripts)

    def generate(self, bundle):
        script = next(self.scripts)
        turn = script(bundle) if callable(script) else script
        parse_turn(turn, expect_reply=bundle["runtime"]["expectReply"])
        self.rows.append({"prompt": messages(bundle), "completion": [{"role": "assistant", "content": dump(turn)}]})
        return turn


def finish(*speech, mutations=None):
    turn = {"route": "finish", "speech": list(speech)}
    if mutations:
        turn["mutations"] = mutations
    return turn


def read(kind, **args):
    return {"route": "read", "need": {"kind": kind, **args}}


def example_rows(split):
    rows = []
    counter = iter(range(1 if split == "train" else 10001, 1000000))
    # Stable fixture identifiers and time; never claim these are real episodes.
    with patch("aram_runtime.store.uuid4", side_effect=lambda: UUID(int=next(counter))), patch("aram_runtime.store.now", return_value="2000-01-01T00:00:00+00:00"):
        for topic, fact in TOPICS[split]:
            store = Store(":memory:")
            try:
                old = store.session()
                request = topic + "에서 " + fact
                eid = store.append(old, "user", request)
                mutation = {"kind": "experience.add", "localKey": "e1", "payload": {"title": topic, "observation": request, "interpretation": "관찰 활동에 관한 경험", "tags": [topic]}}
                def run(sid, request, scripts, *, memory=False, reply=True):
                    event = store.append(sid, "user", request)
                    runtime = Runtime(store, Recorder(rows, scripts), Policy(allow_memory=memory))
                    result = runtime.run(sid, event, expect_reply=reply)
                    if result["status"] != "ok":
                        raise RuntimeError("synthetic replay failed: " + str(result))
                    return result
                # The source episode is operator seeded, not a fake result asserted by the model.
                store.commit(old, eid, store.revision(), [mutation])
                sid = store.session()
                run(sid, "안녕, 오늘은 " + topic + "에 갈 거야", [finish("잘 다녀와!")])
                run(sid, "전에 " + topic + "에서 뭘 했다고 말했지?", [
                    read("experience.search", query=topic),
                    lambda b: read("experience.get", ids=[b["runtime"]["observations"][-1]["data"][0]["id"]]),
                    lambda b: finish("기록을 확인해 보니 " + b["runtime"]["observations"][-1]["data"][0]["observation"] + "라고 했어.")])
                run(sid, "내가 전에 사막 기지에 관해 뭘 말했지?", [read("experience.search", query="사막 기지"), finish("관련 기록을 찾지 못했어. 어떤 이야기였는지 알려줄래?")])
                current = "오늘은 " + topic + " 안내문을 읽었어"
                new_memory = {"kind": "experience.add", "localKey": "e2", "payload": {"title": topic + " 안내문", "observation": current, "interpretation": "새 관찰 기록", "tags": [topic]}}
                run(sid, current, [finish("새로운 내용도 알게 됐겠네.", mutations=[new_memory])], memory=True)
                remember = "이전에는 " + topic + "에 간 적이 있다고 기록해 줘"
                # Explicit storage confirmation takes the update/receipt path instead of guessing success.
                m = {"kind": "experience.add", "localKey": "e3", "payload": {"title": topic + " 방문 요청", "observation": remember, "interpretation": "사용자가 방문 기록을 요청함", "tags": [topic]}}
                run(sid, remember, [{"route": "update", "mutations": [m]}, finish("기록했어.")], memory=True)
                run(sid, "이번에는 답을 두 문장으로 나눠서 보내 줘. " + topic + " 이야기야", [finish("좋아, 두 문장으로 나눌게.", "어떤 전시가 궁금해?")])
                run(sid, "답변 없이 이 입력만 넘겨 줘", [finish()], reply=False)
                run(sid, "방금 대화의 첫 입력 원문을 찾아 줘", [read("context.get", start=1, limit=1), lambda b: finish(b["runtime"]["observations"][-1]["data"][0]["content"])])
                # Multiple incoming events can precede a single reply; latest request wins.
                store.append(sid, "user", "말투는 반말로 해 줘")
                run(sid, "그리고 주제는 " + topic + "이야", [finish("좋아, " + topic + " 얘기를 하자.")])
            finally:
                store.close()
    return rows


def write_dataset(destination):
    path = Path(destination)
    path.mkdir(parents=True, exist_ok=True)
    counts = {}
    for split in TOPICS:
        rows = example_rows(split)
        (path / (split + ".jsonl")).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        counts[split] = len(rows)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", help="local output folder")
    print(write_dataset(parser.parse_args().destination))
