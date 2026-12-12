"""Short, non-persistent CPU measurement. Local checkpoint only; no decoding or action submission."""
import argparse
import json
import platform
import time
from pathlib import Path


def run(heart, prompts):
    import torch
    from statistics import median
    def timed(ids):
        start = time.perf_counter()
        result = heart.observe(ids)
        return result,(time.perf_counter()-start)*1000

    heart.clear()
    first,cold_ms = timed(prompts[0])
    warm,repeat_ms = timed(prompts[0])
    diff = (warm.logits-first.logits).abs().max().item()
    # Actual consecutive A1 inputs; measure separate teacher-forced one-token work.
    transitions=[]
    for ids in prompts[1:]:
        sample,ms = timed(ids)
        transitions.append(dict(tokens=len(ids),reused=sample.reused,ms=ms))
    heart.clear()
    last,baseline = timed(prompts[-1])
    tail_diff = (sample.logits-last.logits).abs().max().item()
    if max(tail_diff,diff)>1e-3:
        raise RuntimeError(f"cold/warm logit mismatch: {diff}, {tail_diff}")
    heart.clear()
    fixed = prompts[0]
    timed(fixed[:-8])
    steps = [timed(fixed[:n])[1] for n in range(len(fixed)-7,len(fixed)+1)]
    buffers = list(heart.model.parameters()) + list(heart.model.buffers())
    resident = sum(t.numel()*t.element_size() for t in buffers)
    cfg = heart.model.config
    return dict(scope="existing prompt replay only", device=platform.processor(),
                threads=torch.get_num_threads(),model_tensor_bytes=resident,
                kv_bytes_per_token=2*cfg.num_hidden_layers*cfg.num_key_value_heads*cfg.head_dim*4,
                first_ms=cold_ms,repeat_ms=repeat_ms,transitions=transitions,
                last_cold_ms=baseline,max_abs_logit_error=max(tail_diff,diff),
                fixed_single_step_median_ms=median(steps))


def contrast_inputs(adapter):
    """Existing identity controls, identical forced speech boundary. No generated answers."""
    from training.aram_v2_author import draft,orders
    orders_by_id = orders("identity")
    prompts = []
    for key in ("I13","I14","I01","I19"):
        opening = orders_by_id[key]["opening"]
        source = dict(slot=key,seed=opening["seed"],answers=None,turns=[dict(user=opening["user"])])
        messages = draft(source)["next_ticket"]["messages"]
        prompts.append(adapter.encode_completion(messages,"@say\n",4096)["input_ids"][:-1])
    return prompts


def trial(heart,prompts,limit=.1):
    """Measure imitating the effect of supplied Self, then restore. No persistent output."""
    heart.clear()
    plain,guided,guard,held = [heart.observe(ids) for ids in prompts]
    result = dict(scope="forced @say boundary only, no formation or retention verdict", fit_ids=["I13","I14"], guard_id="I01", screen_id="I19", spill_limit=limit,teacher_gap_l2=(guided.logits-plain.logits).norm().item())
    try:
        pairs = [(plain,guided)]
        edit = heart.propose(pairs,[guard],strength=.3)
        pred = heart.preview(edit,[plain,guard,held])
        result.update(anchor_shift_l2=(pred[0]-plain.logits).norm().item(),
                      protected_shift_l2=(pred[1]-guard.logits).norm().item(),
                      held_shift_l2=(pred[2]-held.logits).norm().item())
        heart.screened_apply(edit,pairs,[held],max_spill=limit)
        heart.clear()
        observed = heart.observe(prompts[0]).logits
        result.update(status="temporary_edit",after_gap_l2=(observed-guided.logits).norm().item(),
                      forecast_max=(observed-pred[0]).abs().max().item())
    except ValueError as e:
        result.update(status="rejected",reason=str(e))
    finally:
        heart.undo()
        heart.clear()
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("snapshot",type=Path)
    parser.add_argument("--threads",type=int,choices=range(1,9),default=4)
    parser.add_argument("--trial",action="store_true",help="temporary Self ablation with undo")
    args=parser.parse_args()
    import torch
    import psutil
    from .prefix import inputs,load_production_adapter
    from .engine import Heart

    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    tok=load_production_adapter(args.snapshot)
    prompts=inputs(tok)
    if psutil.virtual_memory().available < 9*1024**3:
        parser.error("insufficient free RAM for this conservative local loading probe")
    start=time.perf_counter()
    heart=Heart.local(args.snapshot)
    load_s=time.perf_counter()-start
    report=run(heart,prompts)
    if args.trial:
        report["self_trial"]=trial(heart,contrast_inputs(tok))
    mem=psutil.Process().memory_info()
    report.update(load_s=load_s,rss_bytes=mem.rss,windows_peak_working_set=getattr(mem,"peak_wset",None))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
