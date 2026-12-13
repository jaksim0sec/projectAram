"""Open validation reference replay only; never a live model score or training export."""
import hashlib
import json
from pathlib import Path

from aram_chain import Chain, Generation, Policy, COGNITION_PROFILE, successor, require
from training import aram_v2_exp1 as trainer
from training.aram_v2_production import load_production_adapter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/candidates/four-theme-eval/open-validation-r1.json"


def run(output, snapshot):
    adapter = load_production_adapter(snapshot)
    raw = SOURCE.read_bytes()
    data = json.loads(raw)
    require(data["purpose"] == "open_validation_candidate_only" and
            data["training_authorized"] is False and data["sealed"] is False and
            data["independent_review"] is False, "not an open validation draft")
    require([c["id"] for c in data["cases"]] == ["V04","V05","V08","V09","V22"],
            "unexpected validation draft allocation")
    require(sum(len(c["turns"]) for c in data["cases"]) == 16, "turn count")
    commands = successor.note_commands(Policy().commands + ("note",))
    report = dict(schema="four-theme-open-validation-reference-replay-v1",
                  source_sha256=hashlib.sha256(raw).hexdigest(),
                  runtime=trainer.fingerprint(COGNITION_PROFILE), tokenizer_revision=snapshot.name,
                  live_inference="NOT RUN", independent_review=False,
                  training_authorized=False, calls=[])
    output.mkdir(parents=True,exist_ok=True)
    dest = output / "four-theme-open-validation-reference-replay.json"

    def save():
        dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")

    for case in data["cases"]:
        chain = Chain(":memory:",policy=Policy(profile=COGNITION_PROFILE,commands=commands))
        try:
            chain.seed_cognition(**case["seed"])
            note_ids = {f"seed{i+1}":key for i,key in enumerate(
                k for k,o in chain.inspect()["objects"].items() if o["kind"]=="registered_note")}
            previous = case["seed"]["previous"]
            for i,t in enumerate(case["turns"],1):
                row=dict(history=case["id"],turn=i,status="FAIL",checks={})
                report["calls"].append(row)

                def check(name,ok):
                    row["checks"][name]=bool(ok)
                    require(ok,name)

                for key in chain.inspect()["pending"]:
                    chain.acknowledge(key)
                for item in chain.take_outbox():
                    if item["status"]=="queued":
                        chain.acknowledge_delivery(item["id"])
                if t["input"]:
                    chain.user_event(t["input"])
                ticket=chain.prepare(input_check=adapter.encode)
                messages=ticket.model_input()
                body=messages[1]["content"]
                row["messages"]=messages
                row["reference"]=t["reference"]
                carry_in=body.split("[Previous Thought]\n",1)[1].split("\n\n[Inception]",1)[0]
                inception=body.split("[Inception]\n",1)[1].split("\n\n[Self]",1)[0]
                check("actual_previous",carry_in==previous)
                check("actual_external_input",not t["input"] or
                      json.dumps(t["input"],ensure_ascii=False) in inception)
                check("required_evidence_visible",all(s in body for s in t["must_in"]))
                check("review_metadata_absent", all(s not in body for s in ("open_validation_candidate_only","source_theme","must_in","rubric")))
                target=t["reference"]
                ref=dict(id=f"open-validation/{case['id']}/{i}",family="open-validation/"+case["id"],
                         role="cognition",profile=COGNITION_PROFILE,encoding=successor.ENCODING,
                         commands=list(commands),messages=messages,target=target,review="fixture_only",
                         replay_sha256=hashlib.sha256(json.dumps([messages,target],ensure_ascii=False).encode()).hexdigest())
                encoded=trainer.encode(adapter,ref,4608,fixture=True)
                prefix=list(ticket.cognition_tokens)
                suffix=encoded["input_ids"][len(prefix):]
                check("prefix_mask_EOS",encoded["input_ids"][:len(prefix)]==prefix and
                      encoded["labels"]==[-100]*len(prefix)+suffix and
                      suffix[-1]==adapter.tokenizer.eos_token_id)
                check("exact_completion",adapter.decode_generated(suffix)==Generation(target,True))
                result=chain.submit(ticket,Generation(target,True),input_check=adapter.encode,
                                    request_id=f"open-validation/{case['id']}/{i}")
                state=chain.inspect()
                event=state["objects"][state["history"][-1]]["cognition"]
                memory=[k for k,v in event["memory"]]
                check("actual_memory",memory==[note_ids[n] for n in t["memory"]])
                check("emphasis",event["cues"]==t["cue"])
                check("committed_carry",state["frontier"]==result["carry"])
                parsed=successor.parse(Generation(target,True),commands)[1]
                check("action_order",[r["action"] for r in result["receipts"]]==[x["name"] for x in parsed])
                for act,receipt in zip(parsed,result["receipts"],strict=True):
                    if act["name"]=="say":
                        check("queued_speech",receipt["status"]=="queued_not_delivered")
                    if act["name"]=="note":
                        writes=event["writes"]
                        check("note_registered",len(writes)==1 and
                              state["objects"][writes[0]]["body"]==act["payload"])
                        note_ids[f"write{i}"]=writes[0]
                previous=result["carry"]
                row.update(status="PASS",input_tokens=len(prefix),target_tokens=len(suffix),
                           memory_ids=memory,carry=previous,receipts=result["receipts"])
                save()
                print("OPEN_EVAL_REFERENCE_CALL",case["id"],i,"PASS",len(prefix),len(suffix),flush=True)
        except Exception as exc:
            report["error"]=repr(exc)
            save()
            raise
        finally:
            chain.close()
    report["summary"]=dict(histories=5,calls=16,passed=sum(x["status"]=="PASS" for x in report["calls"]),
                            checks=sum(len(x["checks"]) for x in report["calls"]))
    require(report["summary"]["passed"]==16,"incomplete reference replay")
    report["status"]="PASS"
    save()
    print("OPEN_EVAL_REFERENCE_PASS",json.dumps(report["summary"]),flush=True)
