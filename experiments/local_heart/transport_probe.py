"""One immutable A1 trace. No sampling, preference labels or training."""
from pathlib import Path
import json

from .transport import capture, compare, direct_score, preview, localization


def trace(adapter):
    from training.aram_v2_author import draft,orders
    from training.aram_v2_production import load
    data = load(Path(__file__).resolve().parents[2]/"data/candidates/cognition-v1/A1.json")
    removal = data["seed"]["self_text"].splitlines()[1]+"\n"
    calls = []
    for row in draft(data,adapter)["evidence"]:
        messages = row["messages"]
        text = messages[-1]["content"]
        if text.count(removal)!=1 or removal not in text.split("[Self]")[-1].split("[Memory]")[0]:
            raise ValueError("ambiguous ablation")
        reduced = messages[:-1]+[dict(messages[-1],content=text.replace(removal,"",1))]
        full, plain = adapter.encode(messages), adapter.encode(reduced)
        tail = adapter.encode_completion(messages,row["target"],4096)["input_ids"][len(full):-1]
        clean_tail = adapter.encode_completion(reduced,row["target"],4096)["input_ids"][len(plain):-1]
        if len(tail)<12 or tail!=clean_tail or full[-1]!=plain[-1]:
            raise ValueError("unaligned suffix")
        # Reverse only the differing token span, including any boundary merges.
        start = next(i for i,(u,v) in enumerate(zip(full,plain)) if u!=v)
        common = next(i for i,(u,v) in enumerate(zip(reversed(full),reversed(plain))) if u!=v)
        stop = len(full)-common
        shuffled = full[:start]+full[start:stop][::-1]+full[stop:]
        if shuffled==full or stop<=start:
            raise ValueError("invalid permutation")
        calls.append([p+tail[:12] for p in (plain,full,shuffled)])
    checks = []
    for key in ("I01","I19"):
        entry = orders("identity")[key]["opening"]
        src = dict(slot=key,seed=entry["seed"],answers=None,turns=[dict(user=entry["user"])])
        checks.append(adapter.encode(draft(src)["next_ticket"]["messages"]))
    return calls,checks


def run(heart,adapter,*,diagnose=False):
    calls,checks = trace(adapter)
    heart.clear()
    observations = []
    for prefixes in calls:
        observations.append([capture(heart,p,[len(p)-13+i for i in (0,4,8,12)]) for p in prefixes])
    guard,control = [capture(heart,p,[len(p)-1]) for p in checks]
    pairs = [(a,b) for a,b,_ in observations]
    report,methods = compare(heart,pairs,guard,control)
    # Keep the very same fitted candidates. Compare to a meaningless reorder.
    for name,params in methods.items():
        for result,(a,b,s) in zip(report[name]["turns"],observations):
            p = preview(heart,a,**params)
            ref = preview(heart,b)
            scrambled = preview(heart,s)
            result["closer_to_source"] = bool(((p-ref)**2).sum()<((p-scrambled)**2).sum())
            result["permutation_rms"] = direct_score(ref,scrambled,p,floor=1e-6)["signal_rms"]
    oracle = localization(heart,pairs,methods) if diagnose else None
    heart.clear()
    return dict(methods=report,oracle=oracle,forwards=len(observations)*3+2,
                evaluated=sum(o.evaluated for row in observations for o in row)
                          +guard.evaluated+control.evaluated)


def tiny(adapter):
    """Random weights and authentic token IDs. Measures transport geometry only."""
    import torch
    from transformers import Qwen3Config,Qwen3ForCausalLM
    from .engine import Heart
    torch.set_num_threads(1)
    for seed in (17,33,71):
        torch.manual_seed(seed)
        cfg = Qwen3Config(vocab_size=len(adapter.tokenizer),hidden_size=64,intermediate_size=192,
                          num_hidden_layers=3,num_attention_heads=4,num_key_value_heads=2,
                          head_dim=16,max_position_embeddings=2048,eos_token_id=adapter.eos[0],
                          tie_word_embeddings=True)
        h = Heart(Qwen3ForCausalLM(cfg).eval(),adapter.tokenizer,max_input_tokens=1536)
        result = run(h,adapter,diagnose=True)
        for turn,score in zip(result["oracle"],result["methods"]["down"]["turns"][2:]):
            if turn["down_check"] > 1e-3 or turn["down_logit"] > score["relative"]+1e-4:
                raise ValueError("oracle span violated")
        print("T6_TRANSPORT",seed,json.dumps(result,allow_nan=False),flush=True)
