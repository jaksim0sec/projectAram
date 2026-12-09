"""Local Kanana-2-3B-Instruct boundary; no weights or ML dependencies in the core.

This module imports torch/transformers only when local inference is requested.
No downloads, remote code, training, inference endpoint or external tools.
"""
from pathlib import Path

from . import Generation, require

KANANA_REPOSITORY = "kakaocorp/kanana-2-3b-instruct"
KANANA_REFERENCE_REVISION = "6a5d7889964c4c590299d16e309eabab1f73f8a9"


def _escaped_messages(messages, tokenizer):
    """Prevent literal template control markers in data becoming role delimiters.

    Runtime storage retains the exact originals. Only the model transport
    escapes literal reserved markers; this is not an instruction-following
    security guarantee.
    """
    markers = set(getattr(tokenizer,"all_special_tokens",[]) or [])
    markers.update(("<|im_start|>","<|im_end|>","<think>","</think>",
                    "<tool_call>","</tool_call>","<tool_response>","</tool_response>"))
    output = []
    for msg in messages:
        require(msg["role"] in ("system","user"),"unexpected transport role")
        value = msg["content"]
        for marker in sorted(filter(None,markers),key=len,reverse=True):
            if marker in value:
                # Represent the literal string, not the tokenizer's control token.
                value = value.replace(marker,"".join("\\u%04x"%ord(c) if ord(c)<=0xffff
                                                    else "\\U%08x"%ord(c) for c in marker))
        if msg["role"]=="user":
            # Official template trims message edges. Keep original trailing
            # whitespace inside the content instead of at the trimmed edge.
            value += "\n\n[입력 끝]"
        output.append({"role":msg["role"],"content":value})
    return output


class LocalTransformersAdapter:
    """Existing local causal LM + its actual tokenizer and generation config."""
    def __init__(self, model, tokenizer, *, max_input_tokens=4096, max_new_tokens=512):
        require(type(max_input_tokens) is int and 1<=max_input_tokens<=32768
                and type(max_new_tokens) is int and 1<=max_new_tokens<=2048,
                "invalid token limits")
        self.model,self.tokenizer = model,tokenizer
        self.max_input_tokens,self.max_new_tokens = max_input_tokens,max_new_tokens
        context = getattr(model.config,"max_position_embeddings",None)
        self.context_limit = context if isinstance(context,int) and context>0 else None
        eos = model.generation_config.eos_token_id
        if eos is None:
            eos = tokenizer.eos_token_id
        self.eos = tuple(eos) if isinstance(eos,(list,tuple)) else (eos,)
        require(bool(self.eos) and all(type(x) is int and x>=0 for x in self.eos),
                "missing actual EOS configuration")

    def encode(self,messages):
        ids = self.tokenizer.apply_chat_template(
            _escaped_messages(messages,self.tokenizer), tokenize=True,
            add_generation_prompt=True,thinking_mode="no_think")
        # Transformers versions return either flat IDs or a BatchEncoding.
        if hasattr(ids,"keys"):
            ids = ids["input_ids"]
        if hasattr(ids,"tolist"):
            ids = ids.tolist()
        require(isinstance(ids,list) and all(type(x) is int for x in ids),
                "expected single unbatched token sequence")
        require(0<len(ids)<=self.max_input_tokens,"input token budget exceeded")
        if self.context_limit is not None:
            require(len(ids)+self.max_new_tokens<=self.context_limit,"model context budget exceeded")
        return ids

    def decode_generated(self,token_ids):
        ids = list(token_ids)
        completed = bool(ids and ids[-1] in self.eos)
        body = ids[:-1] if completed else ids
        # Do not silently strip internal control tokens and execute altered text.
        reserved = set(getattr(self.tokenizer,"all_special_ids",[]) or []) | set(self.eos)
        if any(x in reserved for x in body):
            completed = False
        text = self.tokenizer.decode(body,skip_special_tokens=False,
                                     clean_up_tokenization_spaces=False)
        return Generation(text,completed)

    def generate(self,messages):
        import torch
        ids = self.encode(messages)
        device = self.model.get_input_embeddings().weight.device
        inp = torch.tensor([ids],device=device)
        self.model.eval()
        with torch.inference_mode():
            result = self.model.generate(input_ids=inp,attention_mask=torch.ones_like(inp),
                                         do_sample=False,max_new_tokens=self.max_new_tokens,
                                         eos_token_id=list(self.eos),return_dict_in_generate=False)
        require(result.shape[0]==1 and result.shape[1]>=len(ids),"unexpected model output")
        require(result[0,:len(ids)].tolist()==ids,"model output prompt mismatch")
        return self.decode_generated(result[0,len(ids):].tolist())


class KananaAdapter(LocalTransformersAdapter):
    """Kanana-2-3B-Instruct/Qwen3 local checkpoint loader.

    The caller identifies the actual installed snapshot. A name alone is not
    a model download request; the adapter records the configured reference
    but does not assert the supplied weights have that revision.
    """
    @classmethod
    def from_local(cls, model_dir, *, max_input_tokens=4096,max_new_tokens=512,
                   device="cpu"):
        path = Path(model_dir).expanduser().resolve()
        require(path.is_dir() and (path/"config.json").is_file(),
                "existing local model directory required")
        from transformers import AutoTokenizer, AutoModelForCausalLM
        tokenizer = AutoTokenizer.from_pretrained(str(path),local_files_only=True,
                                                   trust_remote_code=False)
        require(bool(getattr(tokenizer,"chat_template",None)),"missing local chat template")
        model = AutoModelForCausalLM.from_pretrained(str(path),local_files_only=True,
                                                   trust_remote_code=False)
        require(getattr(model.config,"model_type",None)=="qwen3",
                "expected Kanana-2/Qwen3 compatible model config")
        model.to(device)
        model.eval()
        adapter = cls(model,tokenizer,max_input_tokens=max_input_tokens,max_new_tokens=max_new_tokens)
        adapter.local_path = str(path)
        return adapter
