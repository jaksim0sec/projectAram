"""CPU-only tokenizer/preflight diagnostics. No model weights, inference, or training."""
import argparse
import hashlib
import json
import resource
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
from training import aram_v2_production as production
from training import aram_v2_exp1 as trainer
from aram_chain import appraisal,episode
from aram_chain.model import LocalTransformersAdapter
from aram_runtime import protocol_sft as durable
from test_aram_v2_production_pipeline import fixture,make_review



def owner_cognition_fixture_test(output, snapshot):
    """Replay the owner's adapted history; preparation is context only, not training approval."""
    from math import isclose
    from aram_chain import Generation
    from training.aram_v2_successor import replay_fixture
    history=ROOT/"docs/training/pilot-preview/history"
    source=production.load(history/"aram_v2_cognition_01_adjusted_fixture.json")
    original_path=history/"aram_v2_cognition_scenario_01-original.json"
    original=production.load(original_path)
    assert hashlib.sha1(("blob "+str(original_path.stat().st_size)+"\0").encode()+original_path.read_bytes()).hexdigest()=="528ef52342d2c482b1a26f2ea77f8ffc703b4cfd"
    adapter=production.load_production_adapter(snapshot)
    entries=replay_fixture(source,adapter)
    assert len(entries)==5
    expected_hv=[(0.5454063666969333,0.05946035575013604),(0.6,0.05),
                 (0.645908,0.0005),(0.646326,0.0212),(0.665771,0.0178)]
    expected_q=[[],[-0.15,-0.30,0.15],[0.15],[0.0],[0.0]]
    notes = source["seed"]["notes"]
    expected_notes=[[],[notes[1],notes[0]]] + [[notes[2],notes[1],notes[0]]]*3
    report=[]
    for i,entry in enumerate(entries):
        row=entry["row"]
        event=entry["evidence"]["event"]
        body=row["messages"][1]["content"]
        h,v=(float(line.split(": ",1)[1]) for line in body.splitlines()[:2])
        assert all(isclose(a,b,abs_tol=0.0001) for a,b in zip((h,v),expected_hv[i])), (i,h,v)
        assert [q["q"] for q in event["q_events"]]==expected_q[i]
        memory=body.split("[Memory]\n",1)[1]
        actual_notes=[line.split(": ",1)[1] for line in memory.splitlines() if line.strip()]
        assert actual_notes==expected_notes[i], (i,actual_notes)
        assert len(event["memory"])==len(actual_notes)
        assert row["review"]=="fixture_only"
        prefix=adapter.encode(row["messages"])
        batch=trainer.encode(adapter,row,4608,fixture=True)
        assert batch["input_ids"][:len(prefix)]==prefix
        assert batch["labels"][:len(prefix)]==[-100]*len(prefix)
        assert adapter.decode_generated(batch["labels"][len(prefix):])==Generation(row["target"],True)
        assert source["seed"]["self_text"] in body
        if i:
            authored=original["turns"][i-1]
            assert row["target"].replace("**살아가는 것**","살아가는 것")==authored["output"]
            actual_previous=body.split("[Previous Thought]\n",1)[1].split("\n\n[Inception]",1)[0]
            assert actual_previous==authored["input"]["previous_thought"], (i,"carry")
            inception=body.split("[Inception]\n",1)[1].split("\n\n[Self]",1)[0]
            if authored["input"]["inception"] is not None:
                question,answer=authored["input"]["inception"].split("\n")
                assert question.removeprefix("[나] ") in inception
                assert "[상대] " in inception
                assert answer.removeprefix("[유저] ") in inception
            else:
                assert not inception.strip(), (i,inception)
        report.append({"turn":i,"H":h,"V":v,"memory_count":len(actual_notes),
                       "q":expected_q[i],"input_tokens":len(prefix),"replay_sha256":row["replay_sha256"],
                       "role":"context_only" if i==0 else "fixture_only"})
    output.mkdir(parents=True,exist_ok=True)
    production.write(output/"owner-cognition-replay.json",{"status":"PASS","training_authorized":False,
        "scope":"scripted targets, live runtime and pinned tokenizer; no model weights or semantic approval",
        "turns":report,"entries":entries})
    print("OWNER_COGNITION_REPLAY_PASS",json.dumps(report,ensure_ascii=False),flush=True)


def tokenizer_test(output):
    from huggingface_hub import snapshot_download
    from transformers import AutoConfig, AutoTokenizer, GenerationConfig
    import transformers
    files=["config.json","generation_config.json","tokenizer.json","tokenizer_config.json",
           "special_tokens_map.json","chat_template.jinja","vocab.json","merges.txt","added_tokens.json"]
    snapshot=Path(snapshot_download(trainer.BASE,revision=trainer.REVISION,allow_patterns=files))
    assert snapshot.name==trainer.REVISION, "snapshot revision mismatch"
    assert not any(p.suffix in (".safetensors",".bin",".pt") for p in snapshot.rglob("*"))
    tokenizer=AutoTokenizer.from_pretrained(snapshot,trust_remote_code=False,local_files_only=True)
    config=AutoConfig.from_pretrained(snapshot,trust_remote_code=False,local_files_only=True)
    generation=GenerationConfig.from_pretrained(snapshot,local_files_only=True)
    adapter=LocalTransformersAdapter(SimpleNamespace(config=config,generation_config=generation),tokenizer)
    hashes={p.name:durable.digest(p) for p in sorted(snapshot.iterdir()) if p.is_file()}
    print("TOKENIZER_IDENTITY",json.dumps({"revision":snapshot.name,"files":hashes,
          "transformers":transformers.__version__,"eos":adapter.eos,"tokenizer_eos":tokenizer.eos_token_id}),flush=True)
    from aram_v2_four_theme_replay import run as four_theme_review_replay
    four_theme_review_replay(output, snapshot)
    from training.aram_v2_four_theme_prepare import prepare as four_theme_prepare
    four_theme_prepare(output / "four-theme-review-replay.json", snapshot, output / "four-theme-prepared")
    from aram_v2_four_theme_open_eval import run as four_theme_open_eval
    four_theme_open_eval(output, snapshot)
    from aram_v2_four_theme_runner_check import run as four_theme_runner_check
    four_theme_runner_check(output, snapshot)
    from aram_v2_four_theme_evaluate_check import run as four_theme_evaluate_check
    four_theme_evaluate_check(output, snapshot)
    owner_cognition_fixture_test(output, snapshot)
    from test_cognition_author import pinned_control, flow_source, pilot_control, identity_control
    from training.aram_v2_author import check_batch, orders
    candidate_adapter = production.load_production_adapter(snapshot)
    from test_cognition_release import exercise
    print("SIGNED_T8_TEMPORARY", exercise(candidate_adapter), flush=True)
    author_report = pinned_control(candidate_adapter)
    from training.aram_v2_author import draft
    source_a1 = production.load(ROOT/"data/candidates/cognition-v1/A1.json")
    a1 = draft(source_a1, candidate_adapter)
    assert a1["status"] == "pending_review" and not a1["training_authorized"]
    assert a1["supervised_indices"] == [0,1,2,3] and a1["flow"]["longest_self_directed"] == 4
    seed = source_a1["seed"]
    previous = seed["previous"]
    assert "과일 가게" in previous and "유진" in seed["self_text"]
    for i,call in enumerate(a1["evidence"]):
        body = call["messages"][1]["content"]
        assert body.split("[Previous Thought]\n",1)[1].split("\n\n[Inception]",1)[0] == previous
        assert "[Inception]\n\n\n[Self]\n" + seed["self_text"] in body
        memory = body.split("[Memory]\n",1)[1]
        assert all((note in memory) == (i >= 1) for note in seed["notes"])
        assert "열두 글자" not in call["target"]
        if i == 0:
            assert "사과는 됐어" not in body + call["target"]
        else:
            assert "사과는 됐어" in body
        previous = call["target"].split("@carry\n",1)[1]
    print("A1_REPLAY_PASS", [r["target_tokens"] for r in a1["evidence"]], flush=True)
    for slot, count in (("T01A", 3), ("T17A", 3), ("T29A", 4)):
        source = production.load(ROOT / f"data/candidates/cognition-v1/{slot}.json")
        assert source["slot"] == slot
        candidate = draft(source, candidate_adapter)
        assert candidate["status"] == "pending_review" and not candidate["training_authorized"]
        assert candidate["supervised_indices"] == list(range(count))
        assert candidate["flow"]["met"] and not candidate["issues"]
        calls = candidate["evidence"]
        if slot == "T01A":
            assert [len(p["event"]["memory"]) for p in calls] == [0, 3, 3]
            assert calls[-1]["result"]["receipts"][0]["action"] == "note"
        if slot == "T29A":
            assert calls[2]["self_directed"] and not calls[2]["pending"]
            assert calls[-1]["result"]["receipts"][0]["status"] == "queued_not_delivered"
        print("T8_OWNER_PREVIEW", slot, [p["target_tokens"] for p in calls], flush=True)
    flow_checks = {"identity": identity_control(candidate_adapter)["identity_comparisons"]}
    for family in ("T01","T12"):
        pilot = check_batch(pilot_control(family), candidate_adapter)
        assert len(pilot["matched_openings"]) == 1 and not pilot["training_authorized"]
        flow_checks[family] = pilot["matched_openings"]
    for pack in ("core", "interest"):
        probes = [flow_source(slot, i) for i,slot in enumerate(orders(pack).values())]
        checked = check_batch(probes, candidate_adapter)
        assert checked["pack"] == pack and not checked["training_authorized"]
        assert all(report["flow"]["met"] for report in checked["reports"])
        assert all(checked["target_tokens"].get(k,0) > 0 for k in ("without_say", "with_say"))
        assert any(r["flow"]["plan"] == "solo" and r["flow"]["speech_actions"].get("self_talk")
                   for r in checked["reports"])
        flow_checks[pack] = {k: checked[k] for k in ("flows", "target_tokens", "supervised_calls")}
    production.write(output/"flow-controls.json", flow_checks)
    print("FLOW_CONTROLS_PASS", json.dumps(flow_checks), flush=True)
    production.write(output/"commission-control.json",author_report)
    print("COGNITION_AUTHOR_PASS",author_report["supervised_indices"],flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        paths=fixture(root)
        # Pin actual downloaded artifact identity instead of the fake fixture hash.
        plan=production.load(root/"plan.json")
        plan["tokenizer_sha256"]=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
        production.write(root/"plan.json",plan)
        triples=[]
        for s in paths:
            r=production.replay(root,s,adapter)
            triples.append((s,r,make_review(root,s,r)))
        result=production.export_fixture(root,triples,adapter)
        report=production.load(result/"preflight.json")
        manifest=production.load(result/"manifest.json")
        assert manifest["fixture_only"] and not manifest["experiment1_training_authorized"]
        try:trainer.inspect_export(result,manifest,adapter,4608)
        except ValueError:pass
        else:raise AssertionError("fixture admitted")
        print("TOKENIZER_ACTUAL_EXPORT",json.dumps(report,ensure_ascii=False),flush=True)
        output.mkdir(parents=True,exist_ok=True)
        from test_aram_v2_approval import actual_signed_fixture
        signed=actual_signed_fixture(snapshot)
        from training.aram_v2_commission import run as replay_commission
        commission=replay_commission(output/"commissioning",snapshot)
        assert commission["trajectories"]==10 and commission["call_counts"]=={"supervised":11,"context_only":9}
        from training.aram_v2_pilot_report import inventory
        inventory_report=inventory(output/"commissioning")
        assert inventory_report["dispositions"]=={"awaiting_review":10}
        production.write(output/"commissioning-inventory.json",inventory_report)
        print("COMMISSIONING_PREVIEW_PASS",commission["call_counts"],flush=True)
        psm_commission=replay_commission(output/"psm-commissioning",snapshot,profile=production.PSM_FIXTURE_PROFILE)
        assert psm_commission["trajectories"]==5 and psm_commission["call_counts"]=={"supervised":20}
        assert not psm_commission["training_authorized"]
        print("PSM_COMMISSIONING_PREVIEW_PASS",psm_commission["call_counts"],flush=True)
        revised=replay_commission(output/"revised-commissioning",snapshot,profile="revised-v1")
        assert revised["trajectories"]==10 and revised["call_counts"]==commission["call_counts"]
        comp=replay_commission(output/"compositional-commissioning",snapshot,profile="compositional")
        assert comp["trajectories"]==3 and comp["call_counts"]=={"supervised":12}
        assert not revised["training_authorized"] and not comp["training_authorized"]
        print("REVISED_COMMISSIONING_PASS",revised["call_counts"],"COMPOSITIONAL_PASS",comp["call_counts"],flush=True)
        lived=replay_commission(output/"lived-commissioning",snapshot,profile="lived-v1")
        assert lived["trajectories"]==3 and lived["call_counts"]=={"supervised":14,"context_only":1}
        assert not lived["training_authorized"]
        print("LIVED_COGNITION_PASS",lived["call_counts"],flush=True)
        from test_psm_production import exercise as psm_exercise
        with tempfile.TemporaryDirectory() as psm_temp:
            psm_report=psm_exercise(Path(psm_temp),adapter)
        print("PSM_ACTUAL_TOKENIZER",json.dumps(psm_report,ensure_ascii=False),flush=True)
        production.write(output/"psm-tokenizer-report.json",psm_report)
        production.write(output/"tokenizer-report.json",{"revision":snapshot.name,"files":hashes,"signed_fixture":signed,
            "report":report,"scope":"actual tokenizer/config only; no model weights or training",
            "fixture_manifest":manifest,"status":"PASS"})


def memory_test(n):
    # Isolate actual inspect_export's global indices, not tokenization/model/row IO.
    # Transient synthetic identities, not a dataset written to disk.
    def rows(root,manifest,split):
        for i in range(n):
            role="cognition" if i%4<2 else ("appraisal" if i%4==2 else "relevance")
            # Scoring pairs need two permutations; use alternating pair IDs.
            if role=="cognition":
                yield {"id":f"{split}-{i}","family":f"{split}-f{i//8}","role":role,
                       "messages":[{"content":f"{split}-{i}"}],"target":"x"}
            else:
                j=i//4; reverse=j%2==1; pair=j//2
                labels=appraisal.KOREAN if role=="appraisal" else episode.LABELS
                symbols=tuple("DCBA" if reverse else "ABCD")
                m=dict(zip(symbols,labels))
                body={"case":f"{split}-{role}-{pair}","choices":m}
                yield {"id":f"{split}-{i}","family":f"{split}-f{i//8}","role":role,
                       "messages":[{"content":"test"},{"content":json.dumps(body,ensure_ascii=False)}],
                       "target":symbols[0],"gold_label":labels[0],"pair_id":f"{split}-{role}-{pair}"}
    manifest={"schema":trainer.SCHEMA,"runtime_files":trainer.fingerprint(),"review_status":"approved",
              "replay_status":"pass","splits":{s:[] for s in ("train","validation","sealed")}}
    base=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    start=time.monotonic()
    with patch.object(trainer,"rows",rows),patch.object(trainer,"check_row",lambda row:row),patch.object(trainer,"encode",lambda *a:{"labels":[1]}):
        report=trainer.inspect_export(Path("."),manifest,None,4608)
    end=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print("MEMORY_INDEX_BENCH",json.dumps({"rows":n*3,"baseline_peak_kib":base,"peak_kib":end,
          "increment_kib":max(0,end-base),"seconds":time.monotonic()-start,
          "scope":"actual global indices; synthetic in-memory metadata; row validation/tokenization stubbed"}),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path)
    p.add_argument("--memory",type=int)
    args=p.parse_args()
    if args.memory is not None:
        assert args.memory in (4000,40000)
        memory_test(args.memory)
    else:
        assert args.output
        tokenizer_test(args.output)
