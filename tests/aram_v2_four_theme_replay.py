"""Review-only replay of 20 four-theme histories; no training or release."""
import hashlib
import json
import math
import re
from pathlib import Path

from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE, successor
from training import aram_v2_exp1 as trainer
from training.aram_v2_production import load_production_adapter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/training/ARAM_V2_FOUR_THEME_CONTINUITY_REINFORCED.md"
# These are authored local answers, not fresh user messages or model outputs.
ANSWER_TURNS = {("24-C", 2), ("25-A", 4), ("25-C", 2)}


def block(text, label):
    return text.split(label + ":\n" + "\x60\x60\x60text\n", 1)[1].split("\n\x60\x60\x60", 1)[0]


def histories(text):
    body = text.split("## Full revised histories\n", 1)[1].split("\n## Exact edit ledger", 1)[0]
    parts = re.split(r"^### (\d\d-[A-E])\n", body, flags=re.M)
    result = []
    for hid, section in zip(parts[1::2], parts[2::2], strict=True):
        pre, *turnparts = re.split(r"^#### Turn \d+\n", section, flags=re.M)
        hv = re.search(r"^H ([^ ]+) / V ([^\n]+)$", pre, re.M)
        seed = dict(h=float(hv[1]), v=float(hv[2]),
                    previous=block(pre, "Previous Thought"), self_text=block(pre, "Self"),
                    notes=re.findall(r"Seed Note \d+:\n\x60\x60\x60text\n(.*?)\n\x60\x60\x60", pre, re.S))
        turns = []
        for t in turnparts:
            incoming = block(t, "External input candidate")
            mem = re.search(r"^Projected Memory IDs: (.*?) \(actual exposure NOT RUN\)\.$", t, re.M)[1]
            cue = re.search(r"^Outgoing cues: (.*?)\.$", t, re.M)[1]
            turns.append(dict(input="" if incoming == "(none)" else incoming,
                              previous=block(t, "Projected incoming Previous Thought"),
                              memory=[] if mem == "none" else mem.split(", "),
                              output=block(t, "Output"), carry=block(t, "Extracted carry"),
                              cues=[] if cue == "none" else cue.split(", ")))
        result.append((hid, seed, turns))
    assert len(result) == 20 and len({h[0] for h in result}) == 20
    assert sum(len(h[2]) for h in result) == 71
    return result


def run(output, snapshot):
    adapter = load_production_adapter(snapshot)
    raw = SOURCE.read_bytes()
    source_sha = hashlib.sha256(raw).hexdigest()
    report = dict(schema="four-theme-review-replay-v1", source_sha256=source_sha,
                  runtime=trainer.fingerprint(COGNITION_PROFILE), tokenizer_revision=snapshot.name,
                  training_authorized=False, semantic_review="pending",
                  scope="authored targets, actual Chain and tokenizer only; simulated fixture events/delivery; no learned inference",
                  calls=[], history_errors=[])
    output.mkdir(parents=True, exist_ok=True)
    dest = output / "four-theme-review-replay.json"

    def save():
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        tmp.replace(dest)

    for hid, seed, turns in histories(raw.decode()):
        commands = successor.note_commands(Policy().commands + ("note",))
        if any(re.search(r"^@ask$", t["output"], re.M) for t in turns):
            commands += ("ask",)
        answers = {}
        for i, t in enumerate(turns):
            if (hid, i+1) in ANSWER_TURNS:
                prior = successor.parse(Generation(turns[i-1]["output"], True), commands)[1]
                questions = [a["payload"] for a in prior if a["name"] == "ask"]
                assert len(questions) == 1 and t["input"], (hid, i)
                answers[questions[0]] = t["input"]
        chain = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE, commands=commands),
                      answers=answers if "ask" in commands else None)
        try:
            chain.seed_cognition(**seed)
            state = chain.inspect()
            note_ids = {f"seed{i+1}": key for i, key in enumerate(
                k for k, o in state["objects"].items() if o["kind"] == "registered_note")}
            expected_self = seed["self_text"]
            h = seed["h"]
            rate = math.log(2) / 4
            goal = h + seed["v"] / rate
            expected_v = seed["v"]
            for i, t in enumerate(turns, 1):
                row = dict(history=hid, turn=i, checks={}, errors=[], target=t["output"])
                report["calls"].append(row)

                def check(name, ok, detail=None):
                    row["checks"][name] = bool(ok)
                    if not ok:
                        row["errors"].append(dict(check=name, detail=detail))

                try:
                    # Retire earlier user inputs, then explicitly simulate delivery of
                    # only actually queued speech. Neither event is invented by the model.
                    for key in chain.inspect()["pending"]:
                        chain.acknowledge(key)
                    delivered = []
                    for item in chain.take_outbox():
                        if item["status"] == "queued":
                            chain.acknowledge_delivery(item["id"])
                            delivered.append(item["id"])
                    row["simulated_delivered_ids"] = delivered
                    if t["input"] and (hid, i) not in ANSWER_TURNS:
                        # A full incoming media fixture uses the existing external
                        # message channel, not a title-only material offer.
                        row["user_event_id"] = chain.user_event(t["input"])
                    ticket = chain.prepare(input_check=adapter.encode)
                    messages = ticket.model_input()
                    row["messages"] = messages
                    before = chain.inspect()
                    body = messages[1]["content"]
                    previous = body.split("[Previous Thought]\n",1)[1].split("\n\n[Inception]",1)[0]
                    inception = body.split("[Inception]\n",1)[1].split("\n\n[Self]",1)[0]
                    self_text = body.split("[Self]\n",1)[1].split("\n\n[Memory]",1)[0].split("\n\n[Note 참조]",1)[0]
                    check("incoming_carry", previous == t["previous"], previous)
                    check("incoming_self", self_text == expected_self, self_text)
                    # Revision 2: check the repaired premises in the actual ticket,
                    # independently of the document's projected carry equality.
                    if hid == "06-C" and i in (2, 3):
                        check("r2_prior_semantic_premise",
                              "'빨리'와 '서둘러'" in previous
                              and ("서둘러서 끝낸 건 아닐" in previous if i == 2
                                   else "결과가 빨라도 서두른 것은 아닐" in previous), previous)
                    if hid == "17-A" and i == 4:
                        check("r2_both_comparison_terms",
                              "기다리는 거랑 기대하는 거" in previous
                              and "내일 시험" in previous, previous)
                    if hid == "25-D" and i == 1:
                        check("r2_contrasting_examples",
                              "눈이 많이 와서 눈을 제대로 뜰 수가 없었어." in inception
                              and "눈이 많이 와서 길에 눈이 쌓였어." in inception, inception)
                    if hid == "25-D" and i == 2:
                        check("r2_both_examples_and_reactions",
                              "눈이 많이 와서 눈을 제대로 뜰 수가 없었어" in previous
                              and "눈이 많이 와서 길에 눈이 쌓였어" in previous
                              and "재밌었지" in previous and "별 느낌은 없었어" in previous, previous)
                    h_in, v_in = [float(s.split(": ", 1)[1]) for s in body.splitlines()[:2]]
                    row.update(H=h_in,V=v_in)
                    check("H_V", math.isclose(h_in,h,abs_tol=1e-12) and
                          math.isclose(v_in,expected_v,abs_tol=1e-12), [h,expected_v])
                    check("input_present", not t["input"] or
                          json.dumps(t["input"], ensure_ascii=False) in inception, inception)
                    check("no_old_user_pending", len(before["pending"]) ==
                          int(bool(t["input"]) and (hid,i) not in ANSWER_TURNS), before["pending"])
                    prefix = list(ticket.cognition_tokens)
                    row["input_tokens"] = len(prefix)
                    try:
                        encoded = trainer.encode(adapter, dict(
                            id=f"review/{hid}/{i}", family="review/"+hid, role="cognition",
                            profile=COGNITION_PROFILE, encoding=successor.ENCODING,
                            commands=list(commands), messages=messages, target=t["output"],
                            review="fixture_only", replay_sha256=hashlib.sha256(
                                json.dumps([hid,i,messages,t["output"]],ensure_ascii=False).encode()).hexdigest()),
                            4608, fixture=True)
                        row["target_tokens"] = len(encoded["labels"]) - len(prefix)
                        check("token_prefix", encoded["input_ids"][:len(prefix)] == prefix)
                        check("loss_mask_EOS", encoded["labels"] ==
                              [-100]*len(prefix)+encoded["input_ids"][len(prefix):]
                              and encoded["labels"][-1] == adapter.tokenizer.eos_token_id)
                        check("completion_roundtrip", adapter.decode_generated(
                            encoded["labels"][len(prefix):]) == Generation(t["output"], True))
                    except Exception as exc:
                        check("tokenizer",False,repr(exc))
                    result = chain.submit(ticket,Generation(t["output"],True),input_check=adapter.encode,
                                          request_id=f"four-theme/{hid}/{i}")
                    after = chain.inspect()
                    event = after["objects"][after["history"][-1]]["cognition"]
                    row.update(result=result, event=event, after=chain.tendency())
                    expected_mem = [note_ids[n] for n in t["memory"]]
                    actual_mem = [k for k,v in event["memory"]]
                    row["memory_bodies"] = [before["objects"][k]["body"] for k in actual_mem]
                    check("visible_memory_ids", actual_mem == expected_mem,
                          dict(expected=expected_mem,actual=actual_mem))
                    # Check full rendered Note bodies as well as the journal's actual exposure.
                    mem_text = "\n\n".join(f'{after["aliases"][k]}: {before["objects"][k]["body"]}'
                                           for k in actual_mem)
                    check("memory_text", body.split("[Memory]\n",1)[1] == mem_text,
                          body.split("[Memory]\n",1)[1])
                    check("outgoing_carry", result["carry"] == t["carry"] ==
                          after["frontier"], result["carry"])
                    check("emphasis", event["cues"] == t["cues"], event["cues"])
                    q = [float(x) for x in re.findall(r"^q: ([+-]?\d+(?:\.\d+)?)$", t["output"], re.M)]
                    check("q_order", [x["q"] for x in event["q_events"]] == q, event["q_events"])
                    if (hid,i) in ANSWER_TURNS:
                        prior_receipts=[r["public"] for r in before["receipts"] if r["public"]["action"]=="ask"]
                        check("actual_ask_receipt",len(prior_receipts)==1 and prior_receipts[0]["status"]=="ok"
                              and [r["body"] for r in prior_receipts[0]["results"]]==[t["input"]],
                              prior_receipts)
                    parsed = successor.parse(Generation(t["output"],True),commands)[1]
                    check("action_order", [x["action"] for x in result["receipts"]] ==
                          [x["name"] for x in parsed])
                    for act, receipt in zip(parsed,result["receipts"],strict=True):
                        n=act["name"]
                        if n=="self":
                            expected_self=act["payload"]
                            current=[o["body"] for o in after["objects"].values()
                                     if o["kind"]=="self_document" and o["active"]]
                            check("whole_self_replace",current==[expected_self],current)
                            if hid=="24-A":
                                check("preserve_unrelated_self", "느낌표는 하나면 충분하지 않나." in expected_self
                                      and "전에 끝말잇기에서 내가 졌는데" in expected_self)
                        elif n=="note":
                            writes=event["writes"]
                            check("registered_note",len(writes)==1 and
                                  after["objects"][writes[0]]["body"]==act["payload"],writes)
                            if writes:
                                note_ids[f"write{i}"]=writes[0]
                            if hid == "17-B" and i == 5:
                                check("r2_note_scope", len(writes)==1 and
                                      "이 다섯 단어 고리에서 기사 대신 기차를 고르면" in after["objects"][writes[0]]["body"]
                                      and "바로 사과로 이어지지 않는다" in after["objects"][writes[0]]["body"])
                        elif n=="ask":
                            # No answer for terminal questions; no fake successful receipt.
                            answer=answers.get(act["payload"])
                            check("ask_dispatch",receipt["status"]==("ok" if answer is not None else "no_answer")
                                  and [r["body"] for r in receipt["results"]]==([] if answer is None else [answer]),
                                  receipt)
                        elif n=="say":
                            check("queued_speech",receipt["status"]=="queued_not_delivered")
                    h=goal+(h-goal)*2**(-1/4)
                    for x in q:
                        goal=max(-1.,min(1.,goal+0.8*x))
                    expected_v=(goal-h)*rate
                    post=row["after"]
                    check("post_H_V",math.isclose(post["H"],h,abs_tol=1e-12) and
                          math.isclose(post["V"],expected_v,abs_tol=1e-12),[h,expected_v])
                    row["status"]="PASS" if not row["errors"] else "FAIL"
                    print("FOUR_THEME_CALL",hid,i,row["status"],row["input_tokens"],
                          row.get("target_tokens"),len(actual_mem),flush=True)
                    if row["errors"]:
                        print("FOUR_THEME_CALL_ERRORS",hid,i,json.dumps(row["errors"],ensure_ascii=False),flush=True)
                    save()
                except Exception as exc:
                    row["errors"].append(dict(check="native_replay",detail=repr(exc)))
                    row["status"]="FAIL"
                    save()
                    print("FOUR_THEME_CALL_ERRORS",hid,i,repr(exc),flush=True)
                    break
        except Exception as exc:
            report["history_errors"].append(dict(history=hid,error=repr(exc)))
            save()
        finally:
            chain.close()
    passed=sum(r.get("status")=="PASS" for r in report["calls"])
    report["summary"]=dict(histories=20, expected_calls=71, attempted=len(report["calls"]),
                           passed=passed, failed=len(report["calls"])-passed,
                           unattempted=71-len(report["calls"]), history_errors=report["history_errors"],
                           max_input_tokens=max((r.get("input_tokens",0) for r in report["calls"]),default=0),
                           max_target_tokens=max((r.get("target_tokens",0) for r in report["calls"]),default=0))
    report["status"]="PASS" if passed==71 and not report["history_errors"] else "FAIL"
    save()
    print("FOUR_THEME_REPLAY_"+report["status"],json.dumps(report["summary"],ensure_ascii=False),flush=True)
    assert report["status"]=="PASS", report["summary"]
