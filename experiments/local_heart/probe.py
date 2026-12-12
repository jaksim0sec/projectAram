"""Short, read-only CPU measurement. Local checkpoint only; no decoding or action submission."""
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


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("snapshot",type=Path)
    parser.add_argument("--threads",type=int,choices=range(1,9),default=4)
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
    mem=psutil.Process().memory_info()
    report.update(load_s=load_s,rss_bytes=mem.rss,windows_peak_working_set=getattr(mem,"peak_wset",None))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
