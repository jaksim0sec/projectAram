"""Read actual masked prompts, sample keys only from random tiny Qwen3."""
import json
from pathlib import Path

import numpy as np

from .capacity import capacity, openings, without_self


def token_budget(adapter):
    from training.aram_v2_author import draft
    from training.aram_v2_production import load
    data = load(Path(__file__).resolve().parents[2]/"data/candidates/cognition-v1/A1.json")
    lengths = []
    for row in draft(data,adapter)["evidence"]:
        messages = row["messages"]
        _,masked = without_self(messages)
        calls = []
        for m in (messages,masked):
            encoding = adapter.encode_completion(m,row["target"],4096)
            calls.append(len(encoding["input_ids"]))
        lengths.append(calls)
    return lengths


def probe(adapter):
    from peft import LoraConfig,get_peft_model
    from transformers import Qwen3Config,Qwen3ForCausalLM
    import torch
    torch.set_num_threads(1)
    prompts = dict((k,adapter.encode(m)) for k,m in openings())
    if list(prompts)!=[f"I{i:02d}" for i in range(1,21)]:
        raise ValueError("unexpected identity layout")
    print("T7_LENGTHS",json.dumps(token_budget(adapter)),flush=True)
    for seed in (17,33,71):
        torch.manual_seed(seed)
        cfg = Qwen3Config(vocab_size=len(adapter.tokenizer),hidden_size=64,intermediate_size=192,
                          num_hidden_layers=3,num_attention_heads=4,num_key_value_heads=2,
                          head_dim=16,max_position_embeddings=2048,eos_token_id=adapter.eos[0],
                          tie_word_embeddings=True)
        base = Qwen3ForCausalLM(cfg)
        model = get_peft_model(base,LoraConfig(r=16,lora_alpha=32,lora_dropout=.05,
            target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],
            bias="none",task_type="CAUSAL_LM")).eval()
        proj = base.model.layers[-1].mlp.down_proj
        a = proj.lora_A["default"].weight.detach().numpy()
        b = proj.lora_B["default"].weight.detach().numpy()
        rows = []
        def tap(module,args):
            rows.append(args[0][0,-1].float().numpy().copy())
        handle = proj.register_forward_pre_hook(tap)
        try:
            with torch.inference_mode():
                for ids in prompts.values():
                    # No LM head, decoding, labels or model updates.
                    base.model(input_ids=torch.tensor([ids]),use_cache=False)
        finally:
            handle.remove()
        if len(rows)!=20:
            raise ValueError("expected one key per opening")
        results = {}
        for n in (1,4,8,12,16):
            out = capacity(a,rows[:n],rows[16:])
            if (max(out["early"]["leak"],out["late"]["leak"],out["containment"])>1e-6
                    or min(np.subtract(out["early"]["reach"],out["late"]["reach"])) < -1e-6):
                raise ValueError("span or protection violation")
            results[n] = out
        print("T7_CAPACITY",seed,json.dumps(dict(output_rank=int(np.linalg.matrix_rank(b)),
              rows=results),allow_nan=False),flush=True)
        del model,base,proj


if __name__ == "__main__":
    from huggingface_hub import snapshot_download
    from training.aram_v2_production import TOKENIZER_FILES,load_production_adapter
    from aram_chain.model import KANANA_REPOSITORY,KANANA_REFERENCE_REVISION
    path = snapshot_download(KANANA_REPOSITORY,revision=KANANA_REFERENCE_REVISION,
                             allow_patterns=list(TOKENIZER_FILES),local_files_only=True)
    probe(load_production_adapter(path))
