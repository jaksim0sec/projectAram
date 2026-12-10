"""Actual HF Trainer/PEFT CPU fault injection for training.aram_v2_exp1.fit.
Only tiny random local weights and synthetic tokenized rows; no real corpus or GPU.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from training import aram_v2_exp1 as exp
from aram_runtime import protocol_sft as durable


def worker(output, mode, fault, events):
    import torch
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast, Trainer, TrainerCallback, set_seed
    from peft import LoraConfig, get_peft_model
    from tokenizers import Tokenizer, models, pre_tokenizers
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    set_seed(42)
    vocab = {s:i for i,s in enumerate(["[UNK]","[PAD]","[EOS]"]+[f"w{i}" for i in range(61)])}
    tk = Tokenizer(models.WordLevel(vocab,unk_token="[UNK]"))
    tk.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=tk,unk_token="[UNK]",pad_token="[PAD]",eos_token="[EOS]")
    model = LlamaForCausalLM(LlamaConfig(vocab_size=len(vocab),hidden_size=32,intermediate_size=64,
            num_hidden_layers=1,num_attention_heads=4,num_key_value_heads=4,max_position_embeddings=64,
            pad_token_id=1,eos_token_id=2))
    model.config.use_cache = False
    model = get_peft_model(model,LoraConfig(r=16,lora_alpha=32,lora_dropout=.05,bias="none",
            target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],task_type="CAUSAL_LM"))
    def row(i):
        ids = [3+(i+j*7)%61 for j in range(8+i%4)]+[2]
        return {"input_ids":ids,"attention_mask":[1]*len(ids),"labels":[-100]*3+ids[3:]}
    train = [row(i) for i in range(41)]
    val = [row(i+45) for i in range(5)]
    args=SimpleNamespace(steps=20,accum=2,lr=5e-5,seed=42,resume=mode=="resume",recovery_probe=mode=="probe")
    identity={"trainer":durable.digest(Path(exp.__file__)),"fixture":"tiny-cpu-v1","steps":20}
    def event(value):
        with events.open("a") as f:
            f.write(json.dumps(value)+"\n"); f.flush(); os.fsync(f.fileno())
    def die(reason):
        event({"fault":reason})
        os.kill(os.getpid(),signal.SIGKILL)
    class Fingerprint(TrainerCallback):
        def on_step_end(self,args,state,control,model=None,**kwargs):
            h=hashlib.sha256()
            for n,p in sorted(model.named_parameters()):
                if p.requires_grad:
                    h.update(n.encode());h.update(p.detach().float().cpu().numpy().tobytes())
            event({"step":state.global_step,"sha256":h.hexdigest()})
            if fault=="step12" and state.global_step==12:
                die("after step 12")
    original=Trainer.__init__
    def init(self,*a,**kw):
        original(self,*a,**kw); self.add_callback(Fingerprint())
    Trainer.__init__=init
    if fault=="partial15":
        original_save=torch.save
        def save(obj,f,*a,**kw):
            if isinstance(f,(str,os.PathLike)) and str(f).endswith("checkpoint-15/optimizer.pt"):
                import io
                buf=io.BytesIO();original_save(obj,buf,*a,**kw)
                data=buf.getvalue()
                with open(f,"wb") as stream:
                    stream.write(data[:len(data)//2]);stream.flush();os.fsync(stream.fileno())
                die("partial optimizer checkpoint 15")
            return original_save(obj,f,*a,**kw)
        torch.save=save
    if fault in ("final_seal","later_seal"):
        original_seal=durable.seal_files
        def seal(path):
            original_seal(path)
            if path.name==("checkpoint-20" if fault=="final_seal" else "checkpoint-10"):
                die("after checkpoint seal before recovery marker/rotation")
        durable.seal_files=seal
    exp.fit(args,output,model,tokenizer,train,val,identity,{"synthetic":True},
            cpu_test=True,cpu_reference=mode=="reference")


def main(work):
    work.mkdir(parents=True,exist_ok=False)
    results={}
    def launch(name,mode,fault="none"):
        run=work/name;run.mkdir(exist_ok=True)
        events=run/"events.jsonl"
        log=run/f"attempt-{len(list(run.glob('attempt-*.log')))+1}.log"
        env=dict(os.environ,PYTHONHASHSEED="0",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",
                 TOKENIZERS_PARALLELISM="false",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",
                 CUDA_VISIBLE_DEVICES="")
        with log.open("w") as f:
            result=subprocess.run([sys.executable,__file__,"--worker",str(run/"output"),mode,fault,str(events)],
                 env=env,stdout=f,stderr=subprocess.STDOUT,timeout=180)
        print(name,mode,fault,result.returncode,flush=True)
        if result.returncode not in (0,-9):
            print(log.read_text()[-3000:],flush=True)
        return result.returncode
    def out(name):return work/name/"output"
    def events(name):
        return [json.loads(l) for l in (work/name/"events.jsonl").read_text().splitlines()]
    def tensors(name):
        from safetensors.torch import load_file
        d=load_file(str(out(name)/"adapter"/"adapter_model.safetensors"))
        h=hashlib.sha256()
        for k,v in sorted(d.items()):
            h.update(k.encode());h.update(v.float().numpy().tobytes())
        return h.hexdigest()
    def metrics(name):
        p=out(name)
        return (durable.read_json(p/"baseline.json")["eval_loss"],
                durable.read_json(p/"after.json")["metrics"]["eval_loss"])
    def record(name,ok,**facts):
        results[name]={"pass":bool(ok),**facts}
        print(("PASS " if ok else "FAIL ")+name+" "+json.dumps(facts),flush=True)
    try:
        rc=launch("reference","reference")
        refsteps={e["step"]:e["sha256"] for e in events("reference") if "step" in e}
        assert rc==0 and len(refsteps)==20
        ref=tensors("reference")
        record("reference",True,steps=len(refsteps),adapter_sha256=ref,eval_loss=metrics("reference"))
        def compare(name):
            ev=[e for e in events(name) if "step" in e]
            mismatch=[e["step"] for e in ev if refsteps.get(e["step"])!=e["sha256"]]
            p=out(name)
            return {"mismatch_steps":mismatch,"adapter_equal":tensors(name)==ref,
                    "metrics_equal":metrics(name)==metrics("reference"),
                    "final_step":durable.read_json(p/"training-complete.json")["steps"],
                    "verified_checkpoints":[q.name for q in durable.checkpoints(p/"trainer",False)]}
        def finish(name,checks):
            facts=compare(name)
            record(name,all(checks) and not facts["mismatch_steps"] and facts["adapter_equal"]
                   and facts["metrics_equal"] and facts["final_step"]==20
                   and facts["verified_checkpoints"]==["checkpoint-15","checkpoint-20"],**facts)
        for name,fault in (("sigkill","step12"),("interrupted_save","partial15"),
                           ("fresh_process_resume","later_seal"),("final_checkpoint_resume","final_seal")):
            a=launch(name,"probe")
            b=launch(name,"resume",fault)
            before=len([e for e in events(name) if "step" in e])
            c=launch(name,"resume")
            after=len([e for e in events(name) if "step" in e])
            checks=[a==-9,b==-9,c==0]
            if name=="final_checkpoint_resume":
                checks.append(before==after)
            if name=="interrupted_save":
                checks.append(any((out(name)/"trainer"/durable.QUARANTINE).glob("checkpoint-15.*")))
            finish(name,checks)
        name="corruption"
        a=launch(name,"probe");b=launch(name,"resume","step12")
        p=out(name)/"trainer"/"checkpoint-10"/"optimizer.pt"
        with p.open("r+b") as f:
            f.seek(12);old=f.read(1);f.seek(12);f.write(bytes([old[0]^1]))
        c=launch(name,"resume")
        finish(name,[a==-9,b==-9,c==0,any((out(name)/"trainer"/durable.QUARANTINE).glob("checkpoint-10.*"))])
        name="all_corrupt"
        a=launch(name,"probe");b=launch(name,"resume","step12")
        for p in (out(name)/"trainer").glob("checkpoint-*"):
            (p/durable.SEAL).unlink()
        before=len(events(name));c=launch(name,"resume")
        record(name,a==-9 and b==-9 and c!=0 and len(events(name))==before
              and len(list((out(name)/"trainer"/durable.QUARANTINE).glob("checkpoint-*")))==2,
              returncode=c)
        name="completed_reopen"
        target=work/name
        shutil.copytree(work/"sigkill",target)
        before=len(events(name));c=launch(name,"resume")
        record(name,c==0 and len(events(name))==before,returncode=c)
    finally:
        report={"trainer_sha256":durable.digest(Path(exp.__file__)),
                "persistence_sha256":durable.digest(Path(durable.__file__)),
                "status":"PASS" if len(results)==8 and all(x["pass"] for x in results.values()) else "FAIL",
                "cases":{k:"PASS" if v["pass"] else "FAIL" for k,v in results.items()},
                "scope":"CPU tiny model, synthetic tokenized rows, actual shared fit; no GPU or independent review",
                "details":results}
        durable.atomic_json(work/"fault-tests.json",report)
    if report["status"]!="PASS":
        raise SystemExit(1)


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        worker(Path(sys.argv[2]),sys.argv[3],sys.argv[4],Path(sys.argv[5]))
    else:
        p=argparse.ArgumentParser();p.add_argument("--work",required=True,type=Path)
        main(p.parse_args().work.resolve())
