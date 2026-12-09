"""Bounded local T1 diagnostic; never downloads, trains, or schedules.

Fictional histories are executed against the real runtime. They are developer
fixtures, not training data or evidence of learned cognition. Optional actual
model probes use independent copies of identical committed states.
"""
import argparse
import ast
import json
import time
from pathlib import Path
from . import Chain, ChainError, Generation, Policy, ScriptedAdapter, manual
from .model import KananaAdapter, _escaped_messages


def sizes(text, tokenizer=None):
    return {"characters":len(text), "utf8_bytes":len(text.encode("utf-8")),
            "tokens":None if tokenizer is None else len(tokenizer.encode(text,add_special_tokens=False))}


def prompt_tokens(messages, tokenizer):
    if tokenizer is None:
        return None
    ids=tokenizer.apply_chat_template(_escaped_messages(messages,tokenizer),
                                      tokenize=True,add_generation_prompt=True,
                                      thinking_mode="no_think")
    if hasattr(ids,"keys"):
        ids=ids["input_ids"]
    if hasattr(ids,"tolist"):
        ids=ids.tolist()
    if not isinstance(ids,list) or not all(type(x) is int for x in ids):
        raise ValueError("expected single token sequence")
    return len(ids)


def legacy_manual():
    path=Path(__file__).resolve().parent.parent/"aram_runtime"/"flat_protocol.py"
    tree=ast.parse(path.read_text(encoding="utf-8"))
    for statement in tree.body:
        if isinstance(statement,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="INSTRUCTION" for t in statement.targets):
            return ast.literal_eval(statement.value)
    raise ValueError("legacy manual unavailable")


def scripted(chain, raw):
    return chain.step(ScriptedAdapter([raw]))


def measure_case(chain, name, tokenizer=None, adapter=None, *, resume=False):
    result={"case":name,"variants":{}}
    # Both variants start from the exact same SQLite state; neither output
    # can leak into the other. No automatic second model call on a failure.
    for renderer in ("natural","sectioned"):
        messages=chain.preview(renderer=renderer,resume=resume)
        item={"characters":sum(len(m["content"]) for m in messages),
              "utf8_bytes":sum(len(m["content"].encode("utf-8")) for m in messages),
              "template_tokens":prompt_tokens(messages,tokenizer),
              "inference":"NOT RUN"}
        if adapter is not None:
            clone=Chain(":memory:",policy=chain.policy,answers=chain.answers)
            try:
                chain.db.backup(clone.db)
                ticket=clone.prepare(renderer=renderer,resume=resume)
                if ticket.model_input()!=messages:
                    raise ValueError("comparison snapshots differ")
                start=time.monotonic()
                try:
                    generated=adapter.generate(ticket.model_input())
                    item["output"]=generated.text
                    item["complete"]=generated.complete
                    item["output_size"]=sizes(generated.text,tokenizer)
                    receipt=clone.submit(ticket,generated,input_check=adapter.encode)
                    item["inference"]="RAN"
                    item["runtime_acceptance"]="PASS"
                    item["actions"]=[r["action"] for r in receipt["receipts"]]
                    item["conclude"]=receipt["conclude"]
                    item["lifecycle"]=receipt["lifecycle"]
                except (ChainError,ValueError,RuntimeError) as exc:
                    item["inference"]="ATTEMPTED"
                    item["runtime_acceptance"]="FAIL"
                    item["error"]=str(exc)
                finally:
                    item["seconds"]=round(time.monotonic()-start,3)
            finally:
                clone.close()
        result["variants"][renderer]=item
    return result


def audit(tokenizer=None,adapter=None):
    """A small set of paired input snapshots, not an accuracy benchmark."""
    policy=Policy(commands=Policy().commands+("ask",),max_seconds=180)
    pairs=[("say","@say 알겠어.","@say\n알겠어.\n\n"),
           ("search","@search 색의 관계","@search\n색의 관계\n\n"),
           ("read_two","@recall m1 m2","@read\nr1 r2\n\n")]
    result={"evidence":"LOCAL MODEL PROBE" if adapter is not None else "SCRIPTED SNAPSHOTS",
            "semantic_quality":"REVIEW REQUIRED" if adapter is not None else "NOT RUN",
            "legacy_manual":sizes(legacy_manual(),tokenizer),
            "current_default_manual":sizes(manual(Policy().commands),tokenizer),
            "current_fixture_manual":sizes(manual(policy.commands),tokenizer),
            "comparison_note":"Different capability coverage; operation strings exclude the V2 mandatory handoff.",
            "operations":[{"operation":n,"v1":sizes(a,tokenizer),"v2":sizes(b,tokenizer)} for n,a,b in pairs],
            "mandatory_handoff_example":sizes("@conclude\n이 생각은 다음에 이어도 되겠다.",tokenizer),
            "cases":[]}
    c=Chain(":memory:",policy=policy,answers={})
    try:
        result["cases"].append(measure_case(c,"cold",tokenizer,adapter))
        c.material("색 대비","파랑과 노랑을 나란히 놓으면 경계가 잘 보인다.")
        c.material("단어 반복","같은 단어를 반복하면 리듬이 생긴다.")
        # Get the actual visible reference from the runtime rather than
        # assuming fixture IDs or putting a teacher-written persona in state.
        _,state=c._load()
        _,offered,_,_=c._snapshot(state)
        ref=next(r for r,v in offered.items() if state["objects"][v["id"]]["title"]=="색 대비")
        scripted(c,"두 가지가 있네. 색부터 볼까?\n@read\n"+ref+"\n\n@conclude\n색의 관계가 궁금해서 읽어 봤어.")
        scripted(c,"차이를 비교하니까 관계가 보이네.\n@self\n색을 놓고 비교하는 게 재밌었어. 다른 소재에서도 그런지 궁금해.\n\n@conclude\n단어에서도 관계를 발견할 수 있을까?")
        result["cases"].append(measure_case(c,"authored_continuity",tokenizer,adapter))
        scripted(c,"@ask\n반복과 대비를 같이 쓰면 어떨까?\n\n@conclude\n두 방식이 함께 쓰이는 경우를 알아보고 싶었어.")
        c.user_event("너는 색만 좋아한다고 했지?")
        result["cases"].append(measure_case(c,"no_answer_and_external_claim",tokenizer,adapter))
    finally:
        c.close()
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--tokenizer",help="Existing local tokenizer directory; no weights needed")
    mode.add_argument("--model",help="Existing local full model checkpoint, no download")
    p.add_argument("--output-tokens",type=int,default=256)
    p.add_argument("--device",choices=["cpu","cuda","mps"],default="cpu")
    args=p.parse_args(argv)
    tokenizer=adapter=None
    try:
        if args.model:
            adapter=KananaAdapter.from_local(args.model,device=args.device,max_new_tokens=args.output_tokens)
            tokenizer=adapter.tokenizer
        elif args.tokenizer:
            path=Path(args.tokenizer).expanduser().resolve()
            if not path.is_dir():
                raise ValueError("existing local tokenizer directory required")
            from transformers import AutoTokenizer
            tokenizer=AutoTokenizer.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
            if not tokenizer.chat_template:
                raise ValueError("local chat template required")
        print(json.dumps(audit(tokenizer,adapter),ensure_ascii=False,indent=2))
        return 0
    except (ChainError,ImportError,OSError,ValueError) as exc:
        p.exit(2,f"Aram probe: {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
