"""Local Kanana-2-3B-Instruct boundary; no weights or ML dependencies in the core.

This module imports torch/transformers only when local inference is requested.
No downloads, remote code, training, inference endpoint or external tools.
"""
from pathlib import Path
from hashlib import sha256
import inspect
import time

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

    def encode_completion(self, messages, target, limit):
        """Use inference input IDs and supervise only the exact completion and EOS."""
        tok = self.tokenizer
        prefix = self.encode(messages)
        rendered = tok.apply_chat_template(
            _escaped_messages(messages, tok), tokenize=False,
            add_generation_prompt=True, thinking_mode="no_think",
        )
        require(tok.encode(rendered, add_special_tokens=False) == prefix, "runtime prefix mismatch")
        full = tok.encode(rendered + target, add_special_tokens=False)
        if full[:len(prefix)] == prefix:
            suffix = full[len(prefix):]
        else:
            # A BPE token can span the last prompt character and first target character.
            # The inference prefix already exists when the model emits its first token.
            suffix = tok.encode(target, add_special_tokens=False)

        def decode(ids):
            return tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

        reserved = set(tok.all_special_ids) | set(self.eos)
        require(suffix and not set(suffix) & reserved, "reserved or empty completion")
        require(decode(suffix) == target and decode(prefix + suffix) == decode(prefix) + target,
                "completion cannot round trip at inference boundary")
        require(tok.eos_token_id in self.eos, "tokenizer EOS not accepted by runtime")
        completion = suffix + [tok.eos_token_id]
        require(len(completion) <= self.max_new_tokens, "runtime output budget exceeded")
        require(len(prefix) + len(completion) <= limit, "sequence too long; no truncation")
        return {"input_ids": prefix + completion,
                "attention_mask": [1] * (len(prefix) + len(completion)),
                "labels": [-100] * len(prefix) + completion}

    def label_plan(self,messages,labels,*,allow_multi=False):
        """Actual template continuation, not isolated tokenization of a label."""
        prefix = self.tokenizer.apply_chat_template(
            _escaped_messages(messages,self.tokenizer), tokenize=False,
            add_generation_prompt=True,thinking_mode="no_think")
        require(isinstance(prefix,str) and bool(prefix),"missing rendered template")
        ids = self.encode(messages)
        def tokenize(text):
            return list(self.tokenizer.encode(text,add_special_tokens=False))
        require(tokenize(prefix)==ids,"rendered template token mismatch")
        reserved=set(getattr(self.tokenizer,"all_special_ids",[]) or []) | set(self.eos)
        continuations={}
        for label in labels:
            full=tokenize(prefix+label)
            require(full[:len(ids)]==ids,"unstable label prefix")
            suffix=full[len(ids):]
            require(1<=len(suffix)<=(4 if allow_multi else 1)
                    and not set(suffix)&reserved,"invalid label continuation")
            require(self.tokenizer.decode(full,skip_special_tokens=False,
                        clean_up_tokenization_spaces=False)==
                    self.tokenizer.decode(ids,skip_special_tokens=False,
                        clean_up_tokenization_spaces=False)+label,
                    "label continuation does not decode literally")
            require(len(full)<=min(4096,self.max_input_tokens) and
                    (self.context_limit is None or len(full)<=self.context_limit),
                    "appraisal input token budget exceeded")
            continuations[label]=suffix
        require(len(continuations)==4 and len({tuple(x) for x in continuations.values()})==4,
                "non-distinct labels")
        return {"prefix":ids,"continuations":continuations}

    def score_labels(self,messages,labels,*,deadline,plan=None):
        """Forward-only full-vocabulary conditional likelihoods of four labels."""
        import torch
        actual=self.label_plan(messages,labels,allow_multi=True)
        require(plan is None or plan==actual,"label plan mismatch")
        plan=actual
        prefix=plan["prefix"]
        sequences=plan["continuations"]
        require(set(labels)==set(sequences) and len(labels)==4,"label plan mismatch")
        require(bool(prefix) and all(1<=len(v)<=4 and
                len(prefix)+len(v)<=min(4096,self.max_input_tokens)
                and (self.context_limit is None or len(prefix)+len(v)<=self.context_limit)
                for v in sequences.values()),"invalid score budget")
        device=self.model.get_input_embeddings().weight.device
        cuda=device.type=="cuda"
        start=time.monotonic()
        if cuda:
            torch.cuda.reset_peak_memory_stats(device)
        calls=0
        tokens=0
        log_probs={}
        raw={}
        self.model.eval()
        params=inspect.signature(self.model.forward).parameters
        def forward(ids,n):
            nonlocal calls,tokens
            require(time.monotonic()<deadline,"appraisal deadline")
            inp=torch.tensor([ids],device=device)
            options={"input_ids":inp,"attention_mask":torch.ones_like(inp),"use_cache":False}
            if "logits_to_keep" in params:
                options["logits_to_keep"]=n
            elif "num_logits_to_keep" in params:
                options["num_logits_to_keep"]=n
            calls+=1
            tokens+=len(ids)
            out=self.model(**options)
            require(out.logits.ndim==3 and out.logits.shape[0]==1 and out.logits.shape[1]>=n,
                    "unexpected score shape")
            rows=out.logits[0,-n:,:].float()
            require(bool(torch.isfinite(rows).all().item()),"nonfinite logits")
            probs=torch.log_softmax(rows,dim=-1)
            require(bool(torch.isfinite(probs).all().item()),"nonfinite log probabilities")
            require(time.monotonic()<=deadline,"appraisal deadline")
            return rows,probs
        with torch.inference_mode():
            if all(len(v)==1 for v in sequences.values()):
                rows,probs=forward(prefix,1)
                for label,seq in sequences.items():
                    raw[label]=float(rows[0,seq[0]].item())
                    log_probs[label]=float(probs[0,seq[0]].item())
                method="single-token"
            else:
                method="teacher-forced"
                for label,seq in sequences.items():
                    _,probs=forward(prefix+seq[:-1],len(seq))
                    log_probs[label]=sum(float(probs[i,t].item()) for i,t in enumerate(seq))
        return {"token_ids":prefix,"continuations":sequences,"log_probs":log_probs,
                "raw_logits":raw,"method":method,"forward_count":calls,
                "input_tokens":tokens,"wall_seconds":time.monotonic()-start,
                "cuda_peak_bytes":int(torch.cuda.max_memory_allocated(device)) if cuda else None}

    def identify_appraisal(self):
        """Hash the actual local artifact and scorer transport, only on opt-in."""
        import torch
        import transformers
        from . import appraisal,experience
        path=Path(self.local_path)
        require(not (path/"adapter_config.json").exists(),"base checkpoint required")
        files={}
        for file in sorted(path.rglob("*")):
            if not file.is_file() or not (
                file.suffix in (".safetensors",".bin",".json",".model",".jinja",".txt")
                or file.name in ("merges.txt","vocab.txt")):
                continue
            h=sha256()
            with file.open("rb") as stream:
                for chunk in iter(lambda:stream.read(1024*1024),b""):
                    h.update(chunk)
            files[str(file.relative_to(path))]=h.hexdigest()
        require("config.json" in files and any(k.endswith((".safetensors",".bin")) for k in files),
                "checkpoint weights unavailable")
        self.appraisal_identity={"files":files,"template_hash":experience.digest(self.tokenizer.chat_template),
            "scorer_hash":sha256(Path(__file__).read_bytes()+Path(appraisal.__file__).read_bytes()).hexdigest(),
            "prompt_hash":appraisal.PROMPT_HASH,"dtype":str(self.model.get_input_embeddings().weight.dtype),
            "torch":str(torch.__version__),"transformers":str(transformers.__version__),
            "device":str(self.model.get_input_embeddings().weight.device.type),
            "input_tokens":self.max_input_tokens,"output_tokens":self.max_new_tokens,
            "adapter":"base"}
        return self.appraisal_identity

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
                   device="cpu", dtype=None):
        path = Path(model_dir).expanduser().resolve()
        require(path.is_dir() and (path/"config.json").is_file(),
                "existing local model directory required")
        from transformers import AutoTokenizer, AutoModelForCausalLM
        tokenizer = AutoTokenizer.from_pretrained(str(path),local_files_only=True,
                                                   trust_remote_code=False)
        require(bool(getattr(tokenizer,"chat_template",None)),"missing local chat template")
        options={}
        if dtype is not None:
            import torch
            require(dtype in ("float32","fp16","bf16"),"unsupported model dtype")
            options["torch_dtype"]={"float32":torch.float32,"fp16":torch.float16,"bf16":torch.bfloat16}[dtype]
        model = AutoModelForCausalLM.from_pretrained(str(path),local_files_only=True,
                                                   trust_remote_code=False,**options)
        require(getattr(model.config,"model_type",None)=="qwen3",
                "expected Kanana-2/Qwen3 compatible model config")
        model.to(device)
        model.eval()
        adapter = cls(model,tokenizer,max_input_tokens=max_input_tokens,max_new_tokens=max_new_tokens)
        adapter.local_path = str(path)
        return adapter
