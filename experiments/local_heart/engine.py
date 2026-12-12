"""Opt-in, single-owner Qwen3 CPU experiment. Does not replace Chain or execute actions."""
from dataclasses import dataclass
from pathlib import Path

import torch
from torch import nn
from transformers.cache_utils import Cache, DynamicLayer
from aram_chain import COGNITION_PROFILE
from aram_chain.model import LocalTransformersAdapter
from .fit import fit


class _Buffer(DynamicLayer):
    """Batch one, full attention. Crop changes the live view; append overwrites only the suffix."""
    def __init__(self, capacity):
        super().__init__()
        self.capacity = capacity

    def update(self, key_states, value_states, cache_kwargs=None):
        n = self.get_seq_length()
        end = n + key_states.shape[-2]
        if end>self.capacity or key_states.shape!=value_states.shape or key_states.size(0)!=1:
            raise ValueError("KV capacity or layout")
        if not self.is_initialized:
            self.lazy_initialization(key_states)
            shape = (*key_states.shape[:2],self.capacity,key_states.size(-1))
            self._k = key_states.new_empty(shape)
            self._v = value_states.new_empty(shape)
        self._k[...,n:end,:].copy_(key_states)
        self._v[...,n:end,:].copy_(value_states)
        self.keys = self._k[...,:end,:]
        self.values = self._v[...,:end,:]
        return self.keys,self.values


class W8(nn.Module):
    """Rowwise weight-only quantization. Never quantize an entire 3B checkpoint at once."""
    def __init__(self, linear):
        super().__init__()
        if linear.bias is not None or linear.in_features % 32 or linear.out_features % 16:
            raise ValueError("expected aligned bias-free Qwen3 projection")
        w = linear.weight.detach()
        self.register_buffer("q", torch.empty(w.shape, dtype=torch.int8))
        self.register_buffer("scale", torch.empty(len(w), dtype=torch.float32))
        for i in range(0,len(w),512):
            chunk = w[i:i+512].float()
            scale = chunk.abs().amax(1).clamp_min(1e-12) / 127
            self.scale[i:i+512].copy_(scale)
            self.q[i:i+512].copy_((chunk/scale[:,None]).round().clamp_(-127,127))

    def forward(self, x):
        flat = x.reshape(-1,x.shape[-1]).float().contiguous()
        y = torch._weight_int8pack_mm(flat,self.q,self.scale)
        return y.view(*x.shape[:-1],len(self.scale))


def pack_cpu(model):
    """Private inference copy only. Keep tied embedding table in source dtype."""
    if model.config.model_type != "qwen3" or model.training:
        raise ValueError("use a local Qwen3 in eval mode")
    probe = W8(nn.Linear(64,32,bias=False))
    x = torch.randn(3,64)
    torch.testing.assert_close(probe(x), x @ probe.q.float().T * probe.scale,atol=1e-4,rtol=1e-4)
    last = model.model.layers[-1].mlp.down_proj
    def visit(parent):
        for name,child in list(parent.named_children()):
            if child is last or isinstance(child,nn.Embedding):
                continue
            if isinstance(child,nn.Linear):
                setattr(parent,name,W8(child))
            else:
                visit(child)
    visit(model)
    # Only the embeddings remain low precision. Cast their output at lookup.
    for child in model.modules():
        if not isinstance(child,nn.Embedding):
            for param in child.parameters(recurse=False):
                param.data = param.data.float()
    return model


@dataclass
class Sample:
    key: torch.Tensor
    residual: torch.Tensor
    logits: torch.Tensor
    reused: int
    evaluated: int
    owner: object


class Heart(LocalTransformersAdapter):
    runtime_profile = COGNITION_PROFILE

    def __init__(self, model, tokenizer, **limits):
        super().__init__(model,tokenizer,**limits)
        cfg = model.config
        if (cfg.model_type!="qwen3" or model.training or
                any(k!="full_attention" for k in cfg.layer_types) or
                getattr(cfg,"rope_scaling",None) and cfg.rope_scaling.get("rope_type") not in ("default","yarn")):
            raise ValueError("requires eval Qwen3 with full attention and fixed RoPE")
        self.proj = model.model.layers[-1].mlp.down_proj
        if self.proj.weight.dtype != torch.float32 or self.proj.weight.device.type!="cpu":
            raise ValueError("expected CPU float32 final down projection")
        self._original = self._base_id = self._change = None
        self._epoch = object()
        self.clear()

    @classmethod
    def local(cls, directory, **limits):
        # Refuse pickle checkpoints. Use the native Aram template and EOS contract.
        from transformers import AutoModelForCausalLM, AutoTokenizer
        path = Path(directory).resolve(strict=True)
        tok = AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        if not tok.chat_template:
            raise ValueError("missing chat template")
        model = AutoModelForCausalLM.from_pretrained(path,local_files_only=True,
            use_safetensors=True,trust_remote_code=False,dtype="auto",attn_implementation="sdpa")
        return cls(pack_cpu(model.eval()),tok,**limits)

    def clear(self):
        capacity = self.max_input_tokens+self.max_new_tokens
        self.cache = Cache(layers=[_Buffer(capacity) for _ in self.model.model.layers])
        self.prefix = []

    @torch.inference_mode()
    def _forward(self, suffix):
        ids = torch.tensor([suffix],dtype=torch.long)
        embed = self.model.get_input_embeddings()(ids).float()
        try:
            result = self.model(inputs_embeds=embed, past_key_values=self.cache, use_cache=True,
                                logits_to_keep=1,return_dict=True)
            self.cache = result.past_key_values
            self.prefix.extend(suffix)
            if self.cache.get_seq_length()!=len(self.prefix):
                raise RuntimeError("cache length mismatch")
            return result.logits[0,-1].float()
        except BaseException:
            self.clear()
            raise

    def _align(self, ids):
        if not ids or len(ids)>self.max_input_tokens:
            raise ValueError("invalid prompt length")
        shared = 0
        # Last prompt position must run again for fresh logits and projection edits.
        for a,b in zip(self.prefix,ids[:-1]):
            if a!=b:
                break
            shared += 1
        if shared:
            self.cache.crop(shared)
            del self.prefix[shared:]
        else:
            self.clear()
        return shared

    @torch.inference_mode()
    def observe(self, ids):
        """One existing forward, two temporary taps. Never retains full hidden-state stacks."""
        n = self._align(ids)
        saved = []
        def tap(module, args):
            saved.append(args[0][0,-1].detach().float().clone())
        handles = [m.register_forward_pre_hook(tap) for m in (self.proj,self.model.model.norm)]
        try:
            logits = self._forward(ids[n:])
        finally:
            for handle in handles:
                handle.remove()
        key,residual = saved
        return Sample(key,residual,logits.clone(),n,len(ids)-n,self._epoch)

    @torch.inference_mode()
    def generate(self, messages):
        ids = self.encode(messages)
        n = self._align(ids)
        suffix = ids[n:]
        answer = []
        for _ in range(self.max_new_tokens):
            token = int(self._forward(suffix).argmax())
            answer.append(token)
            if token in self.eos:
                break
            suffix = [token]
        return self.decode_generated(answer)

    def propose(self, pairs, guards, **opts):
        if not pairs or not guards or self._original is not None:
            raise ValueError("fit one reviewed bank on a clean base")
        plain,guided = zip(*pairs)
        if any(s.owner is not self._epoch for s in (*plain,*guided,*guards)):
            raise ValueError("foreign or stale observation")
        def matrix(samples, attr):
            return torch.stack([getattr(s,attr) for s in samples]).numpy()
        return fit(matrix(plain,"key"),matrix(plain,"residual"),
                   matrix(guided,"residual"),matrix(guards,"key"),**opts)

    @torch.inference_mode()
    def preview(self, edit, samples):
        """Counterfactual next-token logits, without a transformer pass or KV mutation."""
        if not samples or len(samples)>64 or self._original is not None:
            raise ValueError("preview 1..64 samples against the clean base")
        if any(s.owner is not self._epoch for s in samples):
            raise ValueError("foreign or stale sample")
        keys = torch.stack([s.key for s in samples])
        residuals = torch.stack([s.residual for s in samples])
        shift = (keys @ torch.from_numpy(edit.right).T) @ torch.from_numpy(edit.left).T
        return self.model.lm_head(self.model.model.norm(residuals + shift)).float()

    def screened_apply(self, edit, pairs, controls, *, max_spill):
        """An explicit experimental gate. Never called from generate or a model action."""
        if not (pairs and controls and 0 <= max_spill <= 1):
            raise ValueError("provide anchors, independent controls and a spill limit")
        if any(b.owner is not self._epoch for _,b in pairs):
            raise ValueError("foreign or stale target")
        plain = [a for a,_ in pairs]
        samples = plain + list(controls)
        if len({id(s) for s in samples}) != len(samples):
            raise ValueError("duplicate samples")
        predicted = self.preview(edit,samples)
        movement = (predicted-torch.stack([s.logits for s in samples])).norm(dim=1)
        main = movement[:len(plain)].min().item()
        spill = movement[len(plain):].max().item()
        if not (main > 1e-6 and spill <= max_spill * main):
            raise ValueError(f"off-target change {spill} vs minimum intended change {main}")
        for y,(a,b) in zip(predicted,pairs):
            if not (y-b.logits).norm() < (a.logits-b.logits).norm():
                raise ValueError("anchor did not move closer")
        self.apply(edit)
        return {"min_target_l2":main,"max_control_l2":spill}

    @torch.no_grad()
    def apply(self, edit):
        """Fold once. Only this final matrix is downstream of every cached K/V."""
        if self._original is not None:
            raise ValueError("undo before another trial")
        left,right = torch.from_numpy(edit.left),torch.from_numpy(edit.right)
        w = self.proj.weight
        if not (1<=left.shape[1]<=16 and left.shape[0]==w.shape[0] and right.shape==(left.shape[1],w.shape[1])):
            raise ValueError("edit size")
        changed = torch.addmm(w,left,right)
        if not torch.isfinite(changed).all():
            raise ValueError("non-finite edit")
        self._original = w.detach().clone()
        self._change = (left.contiguous().clone(),right.contiguous().clone())
        w.copy_(changed)
        self._epoch = object()

    def _base_hash(self):
        """Once per immutable inference copy, stream packed bytes without serializing a second model."""
        import hashlib
        import json
        if self._base_id is None:
            h = hashlib.sha256(b"local-heart-v1")
            cfg = self.model.config
            keys = ("model_type","hidden_size","intermediate_size","num_hidden_layers",
                    "num_attention_heads","num_key_value_heads","head_dim","rope_scaling",
                    "rope_theta","max_position_embeddings","rms_norm_eps","hidden_act","vocab_size")
            h.update(json.dumps({k:getattr(cfg,k,None) for k in keys},sort_keys=True).encode())
            target = f"model.layers.{len(self.model.model.layers)-1}.mlp.down_proj.weight"
            tensors = self.model.state_dict()
            if self._original is not None:
                tensors[target] = self._original
            for key,tensor in sorted(tensors.items()):
                h.update(str((key,tuple(tensor.shape),str(tensor.dtype))).encode())
                h.update(memoryview(tensor.detach().contiguous().view(torch.uint8).numpy()).cast("B"))
            self._base_id = h.hexdigest()
        return self._base_id

    def save_change(self, path):
        """One reviewed, content-bound edit. No prompt/token trace or model copy on disk."""
        from safetensors.torch import save
        import hashlib
        import os
        if self._change is None:
            raise ValueError("no active edit")
        blob = save(dict(zip(("left","right"),self._change)),metadata={"base":self._base_hash()})
        data = hashlib.sha256(blob).digest()+blob
        with Path(path).open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())

    def restore_change(self,path):
        """Local trusted files only. Integrity checks are not signatures."""
        from safetensors.torch import load
        from .fit import Edit
        import hashlib
        import json
        with Path(path).open("rb") as src:
            data = src.read(1024*1024+1)
        checksum,blob = data[:32],data[32:]
        if len(data)>1024*1024 or not blob or hashlib.sha256(blob).digest()!=checksum:
            raise ValueError("edit checksum or size")
        size = int.from_bytes(blob[:8],"little")
        if json.loads(blob[8:8+size])["__metadata__"]["base"] != self._base_hash():
            raise ValueError("base mismatch")
        pair = load(blob)
        if set(pair)!={"left","right"} or any(v.dtype!=torch.float32 or v.ndim!=2 for v in pair.values()):
            raise ValueError("invalid factors")
        self.apply(Edit(pair["left"].numpy(),pair["right"].numpy()))

    @torch.no_grad()
    def undo(self):
        if self._original is not None:
            self.proj.weight.copy_(self._original)
            self._original = self._change = None
            self._epoch = object()


def export_standalone(heart, destination):
    """Optional one-off HF export. No Python adapter, memories or KV needed to reload."""
    import copy
    import json
    import tempfile
    from safetensors.torch import save_file
    target = Path(destination).resolve()
    if target.exists():
        raise FileExistsError(target)
    if heart._original is None:
        raise ValueError("no trial edit")
    # Only new destinations. Do not save the packed engine as if it were standard HF.
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)/"model"
        cfg = copy.deepcopy(heart.model.config)
        cfg.tie_word_embeddings = False
        cfg.dtype = torch.float32
        cfg.architectures = ["Qwen3ForCausalLM"]
        cfg.save_pretrained(stage)
        heart.model.generation_config.save_pretrained(stage)
        heart.tokenizer.save_pretrained(stage)
        index = {}
        size = 0
        part = {}
        def flush():
            if not part:
                return
            file = f"model-{len(index):05d}.safetensors"
            save_file(part,str(stage/file),metadata={"format":"pt"})
            index.update(dict.fromkeys(part,file))
            part.clear()
        for name,mod in heart.model.named_modules():
            if isinstance(mod,W8):
                tensors = [("weight",mod.scale[:,None] * mod.q)]
            else:
                tensors = mod.named_parameters(recurse=False)
            for leaf,param in tensors:
                tensor = param.detach().float().contiguous()
                if name == "lm_head" and not isinstance(mod,W8):
                    flush()
                n = tensor.numel()*tensor.element_size()
                if n >= 256*1024**2:
                    flush()
                # Tied embedding and LM head may share the original storage.
                part[f"{name}.{leaf}"] = tensor
                size += n
                if sum(v.numel()*4 for v in part.values()) >= 256*1024**2:
                    flush()
        flush()
        manifest = {"metadata":{"total_size":size},"weight_map":index}
        (stage/"model.safetensors.index.json").write_text(json.dumps(manifest),encoding="utf8")
        if target.exists():
            raise FileExistsError(target)
        stage.rename(target)
