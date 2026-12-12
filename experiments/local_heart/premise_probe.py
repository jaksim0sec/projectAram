"""Linux CPU control, pinned tokenizer and random tiny Qwen3, no text generation."""
import json
import numpy as np

from .premise import checked_ids, fingerprint
from .value_geometry import measure, reads, relative_errors


def probe(adapter):
    import torch
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.set_num_threads(1)
    tickets = [checked_ids(adapter, mode, visible=visible) for mode, visible in (
        ("direct", False), ("direct", True), ("quiet", False), ("quiet", True))]
    if len(set(tickets)) != 4:
        raise ValueError("collapsed tokenizer controls")
    print("T8_INPUT", [(len(ids), fingerprint(ids)) for ids in tickets], flush=True)

    for seed in (17, 33, 71):
        torch.manual_seed(seed)
        cfg = Qwen3Config(vocab_size=len(adapter.tokenizer), hidden_size=128,
                          intermediate_size=192, num_hidden_layers=3, num_attention_heads=8,
                          num_key_value_heads=2, head_dim=16, max_position_embeddings=2048,
                          tie_word_embeddings=True, attn_implementation="eager")
        model = Qwen3ForCausalLM(cfg).eval()
        layer = model.model.layers[1].self_attn
        captures = []
        def record(module, args):
            captures.append(args[0][0].detach().numpy().copy())
        def observe(ids):
            captures.clear()
            result = model.model(input_ids=torch.tensor([ids]), use_cache=False, output_attentions=True)
            x, merged = captures
            att = result.attentions[1][0].numpy()
            # First position is causally prior to every personal token.
            r = np.stack([reads(att[:, i], x) for i in (0, -1)])
            v = layer.v_proj.weight.detach().numpy().reshape(2, 16, 128)
            predicted = np.einsum("tghd,gkd->tghk", r.reshape(2, 2, 4, 128), v)
            actual = merged[[0, -1]]
            np.testing.assert_allclose(predicted.reshape(2, 128), actual, atol=2e-6, rtol=1e-4)
            return r, actual.astype(np.float64)
        hooks = [m.register_forward_pre_hook(record) for m in (layer.v_proj, layer.o_proj)]
        try:
            with torch.inference_mode():
                (r, a), (_, b), (quiet, c), (_, d) = map(observe, tickets)
        finally:
            for hook in hooks:
                hook.remove()
        np.testing.assert_allclose(a[0], b[0], atol=2e-6)
        # Only a local response difference. No claims about meaning or behavior.
        delta = (b[1]-a[1]).reshape(8, 16)
        report, predicted = {}, []
        for start in (0, 4):
            group = slice(start, start+4)
            value, metrics = measure(r[1, group], delta[group], r[0, group], quiet[1, group])
            predicted.append(value)
            report["V"+str(start//4)] = metrics
        o = layer.o_proj.weight.detach().numpy().astype(np.float64)
        direct = (b[1:]-a[1:])@o.T
        out, report["O"] = measure(a[1:], direct, a[:1], c[1:])
        if any(v["guard"] > 1e-5 for v in report.values()):
            raise ValueError("guard leakage")
        # Common post-O units. Held visible response enters only here.
        effects = dict(V=np.vstack(predicted).reshape(1, -1)@o.T, O=out,
                       constant=direct, zero=np.zeros_like(direct))
        report["held_error"] = relative_errors((d[1:]-c[1:])@o.T, effects)
        print("T8_GEOMETRY", seed, json.dumps(report, allow_nan=False), flush=True)
        del model, layer


if __name__ == "__main__":
    from huggingface_hub import snapshot_download
    from aram_chain.model import KANANA_REPOSITORY, KANANA_REFERENCE_REVISION
    from training.aram_v2_production import TOKENIZER_FILES, load_production_adapter
    path = snapshot_download(KANANA_REPOSITORY, revision=KANANA_REFERENCE_REVISION,
                             allow_patterns=list(TOKENIZER_FILES), local_files_only=True)
    probe(load_production_adapter(path))
