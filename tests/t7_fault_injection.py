"""RUNTIME-001/T7 fault-injection harness for the persistence/resume path of t7_lora.py.

CPU only, offline. It runs the real t7_lora.py main()/train() code path (HF Trainer, DurableCheckpoint
callback, checkpoint discovery/validation, --resume, cached evaluation stages, final adapter seal) and kills
the training process with real SIGKILLs at chosen points. Substitutions, all confined to this harness:
  * a tiny random Llama (fixed seed) instead of Kanana-2-3B, a synthetic word-level tokenizer,
    and synthetic rows (never the real sealed test; the file name sft-test.sealed.jsonl is only required
    by t7_lora.py and contains synthetic rows),
  * torch.cuda.is_available()/is_bf16_supported() answer True only when called from t7_lora.py
    (bf16 path = the path the live T4 run recorded in run-identity.json), get_device_name -> "cpu-harness",
  * TrainingArguments(use_cpu=True) (the bf16/fp16 flags chosen by t7_lora.py are kept),
  * GEN_MAX_NEW_TOKENS=4 and --gen-limit 2 to keep generation cheap.
Hyperparameters (LORA, TRAIN incl. grad_accum 8, SAVE_STEPS, KEEP_CHECKPOINTS) are NOT changed.

usage: python tests/t7_fault_injection.py [--trainer data/candidates/p02-r1/t7_lora.py] [--work DIR] [--only a1,c2]
exit code 0 only if every selected scenario passes. Evidence: <work>/results.json and per-scenario logs.
"""
import argparse
import hashlib
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
N_TRAIN, N_EVAL = 168, 6          # 168 rows / (batch 1 x accum 8) = 21 optimizer steps
WORDS = ["w%d" % i for i in range(60)]
APPROVAL = "harness-synthetic-not-an-approval"


# --------------------------------------------------------------------------- worker (one training process)
def worker():
    cfg = json.loads(os.environ["T7H_CFG"])
    trainer_path = Path(cfg["trainer"]).resolve()
    events = open(cfg["events"], "a", encoding="utf-8")

    def emit(**rec):
        rec["pid"] = os.getpid()
        events.write(json.dumps(rec) + "\n")
        events.flush()
        os.fsync(events.fileno())

    def die(where):
        emit(event="sigkill", where=where)
        os.kill(os.getpid(), signal.SIGKILL)

    import torch
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.mkldnn.enabled = False      # oneDNN bf16 kernels were not bitwise reproducible run to run
    import importlib.util
    spec = importlib.util.spec_from_file_location("t7_lora", trainer_path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    T7 = str(trainer_path)

    real_avail, real_bf16 = torch.cuda.is_available, torch.cuda.is_bf16_supported
    torch.cuda.is_available = lambda: True if sys._getframe(1).f_code.co_filename == T7 else real_avail()
    torch.cuda.is_bf16_supported = (lambda *a, **k: True if sys._getframe(1).f_code.co_filename == T7
                                    else real_bf16(*a, **k))
    torch.cuda.get_device_name = lambda *a, **k: "cpu-harness"

    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, LlamaConfig, LlamaForCausalLM
    import transformers
    specials = ["[UNK]", "<|im_start|>", "<|im_end|>", "<|end_of_text|>"]
    vocab = {t: i for i, t in enumerate(specials + ["user", "assistant", "@say", "@search"] + WORDS)}
    tk = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    tk.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
    tok = PreTrainedTokenizerFast(tokenizer_object=tk, unk_token="[UNK]", eos_token="<|im_end|>",
                                  pad_token="<|end_of_text|>", additional_special_tokens=specials[1:3])
    tok.chat_template = ("{% for m in messages %}<|im_start|> {{ m.role }} {{ m.content }} <|im_end|> {% endfor %}"
                         "{% if add_generation_prompt %}<|im_start|> assistant {% endif %}")
    tok.padding_side = "right"
    m.tokenizer = lambda: tok
    m.GEN_MAX_NEW_TOKENS = cfg.get("gen_tokens", 4)

    class TinyAuto:
        @staticmethod
        def from_pretrained(*a, torch_dtype=None, **k):
            torch.manual_seed(1234)
            conf = LlamaConfig(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                               num_attention_heads=4, num_key_value_heads=4, max_position_embeddings=256,
                               pad_token_id=vocab["<|end_of_text|>"], eos_token_id=vocab["<|im_end|>"])
            return LlamaForCausalLM(conf).to(torch_dtype or torch.float32)
    transformers.AutoModelForCausalLM = TinyAuto

    real_ta = transformers.TrainingArguments.__init__
    def ta(self, *a, **k):
        k["use_cpu"] = True                     # CPU instead of the T4; precision flags unchanged
        if cfg.get("disable_save"):
            k["save_strategy"] = "no"           # simulated regression for scenario e3
        real_ta(self, *a, **k)
    transformers.TrainingArguments.__init__ = ta

    fault = cfg.get("fault") or {}

    from transformers import TrainerCallback
    class Probe(TrainerCallback):
        def on_step_end(self, args, state, control, model=None, **kw):
            h = hashlib.sha256()
            for n, p in sorted(model.named_parameters()):
                if p.requires_grad:
                    h.update(n.encode()); h.update(p.detach().float().cpu().numpy().tobytes())
            emit(event="step", step=state.global_step, params=h.hexdigest())
            if cfg.get("step_sleep"):
                time.sleep(cfg["step_sleep"])
            if fault.get("kill_after_step") == state.global_step:
                die("after step %d" % state.global_step)
        def on_log(self, args, state, control, logs=None, **kw):
            emit(event="log", step=state.global_step, logs=logs)
    real_init = transformers.Trainer.__init__
    def tinit(self, *a, **k):
        real_init(self, *a, **k)
        self.add_callback(Probe())
    transformers.Trainer.__init__ = tinit

    def in_ckpt(path, step):
        return ("checkpoint-%d" % step) in str(path)

    if "partial_torch_save" in fault:            # SIGKILL half-way through writing e.g. optimizer.pt
        name, step = fault["partial_torch_save"]
        real_save = torch.save
        def save(obj, f, *a, **k):
            if isinstance(f, (str, os.PathLike)) and str(f).endswith(name) and in_ckpt(f, step):
                import io
                buf = io.BytesIO(); real_save(obj, buf, *a, **k); data = buf.getvalue()
                with open(f, "wb") as s:
                    s.write(data[: len(data) // 2]); s.flush(); os.fsync(s.fileno())
                die("partial %s in checkpoint-%d" % (name, step))
            return real_save(obj, f, *a, **k)
        torch.save = save
    if "partial_adapter" in fault:                # SIGKILL half-way through adapter_model.safetensors
        step = fault["partial_adapter"]
        import peft.peft_model as pm
        real_sf = pm.safe_save_file
        def sf(tensors, filename, *a, **k):
            if in_ckpt(filename, step):
                tmp = filename + ".full"
                real_sf(tensors, tmp, *a, **k)
                data = Path(tmp).read_bytes(); os.remove(tmp)
                with open(filename, "wb") as s:
                    s.write(data[: len(data) // 2]); s.flush(); os.fsync(s.fileno())
                die("partial adapter in checkpoint-%d" % step)
            return real_sf(tensors, filename, *a, **k)
        pm.safe_save_file = sf
    real_seal = m.seal_files
    def seal(path):
        if fault.get("kill_before_seal") == path.name:
            die("before seal of " + path.name)
        return real_seal(path)
    m.seal_files = seal
    real_atomic = m.atomic_json
    def atomic(path, value):
        if fault.get("kill_in_seal") and path.name == m.SEAL and path.parent.name == fault["kill_in_seal"]:
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(value)[:20])
            die("in seal tmp of " + path.parent.name)
        return real_atomic(path, value)
    m.atomic_json = atomic
    if "kill_in_rotation" in fault:               # SIGKILL after deleting part of an old checkpoint
        real_rmtree = shutil.rmtree
        def rmtree(p, *a, **k):
            p = Path(p)
            if p.name.startswith("checkpoint-") and p.parent.name == "trainer" and fault["kill_in_rotation"] in str(p):
                files = sorted(x for x in p.iterdir() if x.is_file())
                for x in files[: len(files) // 2]:
                    x.unlink()
                die("mid-rotation of " + p.name)
            return real_rmtree(p, *a, **k)
        m.shutil.rmtree = rmtree
    if fault.get("kill_in_after_eval"):
        real_gen = m.generate_eval
        def gen(model, tok_, rows_, limit):
            if (Path(cfg["output"]) / "training-complete.json").exists():
                die("during after-training generation")
            return real_gen(model, tok_, rows_, limit)
        m.generate_eval = gen

    sys.argv = [T7, cfg["export"], "--variant", "dedup", "--train", "--allow-unreviewed",
                "--experimental-approval", APPROVAL, "--output", cfg["output"], "--gen-limit", "2"]
    if cfg.get("resume", True):
        sys.argv.append("--resume")
    sys.argv += cfg.get("extra_args", [])
    emit(event="start", argv=sys.argv[1:])
    rc = m.main()
    emit(event="exit", rc=rc)
    raise SystemExit(rc)


# --------------------------------------------------------------------------- synthetic export
def make_export(path):
    path.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7)
    def row(split, i):
        req = " ".join(rng.choice(WORDS) for _ in range(rng.randint(3, 8)))
        out = rng.choice(["@say", "@search"]) + " " + " ".join(rng.choice(WORDS) for _ in range(rng.randint(2, 5)))
        return {"id": "%s-%d" % (split, i), "prompt": [{"role": "user", "content": req}],
                "completion": [{"role": "assistant", "content": out}], "split": split,
                "review": {"approved": False, "status": "SYNTHETIC_HARNESS"}, "provenance": {"turn_index": i % 20}}
    files = {"sft-train.dedup.jsonl": [row("train", i) for i in range(N_TRAIN)],
             "sft-validation.dedup.jsonl": [row("validation", i) for i in range(N_EVAL)],
             "sft-test.sealed.jsonl": [row("test", i) for i in range(N_EVAL)]}
    sha = {}
    for name, rows in files.items():
        data = "".join(json.dumps(r) + "\n" for r in rows).encode()
        (path / name).write_bytes(data)
        sha[name] = hashlib.sha256(data).hexdigest()
    gates = ("counts", "audit_cross_check", "exact_cross_split_leakage", "near_dup_cross_split_leakage",
             "holdout_topic_leakage", "semantic_embedding_dedup")
    manifest = {"synthetic_harness": True, "gates": {g: "PASS" for g in gates},
                "files": {n: {"sha256": sha[n]} for n in ("sft-train.dedup.jsonl", "sft-validation.dedup.jsonl")},
                "sealed_test": {"gates": {"synthetic": "PASS"},
                                "file": {"name": "sft-test.sealed.jsonl", "sha256": sha["sft-test.sealed.jsonl"]}}}
    (path / "manifest.json").write_text(json.dumps(manifest))


# --------------------------------------------------------------------------- driver
class Run:
    def __init__(self, h, name):
        self.h, self.name = h, name
        self.dir = h.work / name
        if self.dir.exists():
            shutil.rmtree(self.dir)
        self.dir.mkdir(parents=True)
        (self.dir / "durable").mkdir()           # stands in for the mounted Drive root
        self.output = self.dir / "durable" / "t7-lora-run"
        self.events = self.dir / "events.jsonl"
        self.attempts = []

    def launch(self, fault=None, output=None, env_extra=None, kill_after_s=None, **cfg):
        out = Path(output or self.output)
        conf = {"trainer": str(self.h.trainer), "export": str(self.h.export), "output": str(out),
                "events": str(self.events), "fault": fault or {}, **cfg}
        env = dict(os.environ, T7H_CFG=json.dumps(conf), PYTHONHASHSEED="0", TOKENIZERS_PARALLELISM="false",
                   HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", MKL_CBWR="COMPATIBLE")
        env.pop("ARAM_DURABLE_OUTPUT_ROOT", None)
        if cfg.get("durable", True):
            env["ARAM_DURABLE_OUTPUT_ROOT"] = str(self.dir / "durable")
        env.update(env_extra or {})
        log = self.dir / ("attempt-%d.log" % (len(self.attempts) + 1))
        t0 = time.time()
        with open(log, "w") as lf:
            p = subprocess.Popen([sys.executable, str(HERE), "--worker"], env=env, stdout=lf, stderr=subprocess.STDOUT)
            try:
                rc = p.wait(timeout=kill_after_s) if kill_after_s else p.wait(timeout=1800)
            except subprocess.TimeoutExpired:
                os.kill(p.pid, signal.SIGKILL)
                rc = p.wait()
        text = log.read_text(errors="replace")
        resume = [l.split(" ", 1)[1] for l in text.splitlines() if l.startswith("P02_T7_RESUME ")]
        a = {"rc": rc, "seconds": round(time.time() - t0, 1), "log": str(log.relative_to(self.h.work)),
             "resume_from": resume[-1] if resume else None, "done": "P02_T7_LORA_DONE" in text,
             "tail": [l for l in text.splitlines() if l.strip()][-1:]}
        self.attempts.append(a)
        return a

    def ev(self):
        return [json.loads(l) for l in self.events.read_text().splitlines()] if self.events.exists() else []

    def ckpts(self, out=None):
        t = Path(out or self.output) / "trainer"
        return sorted((p.name for p in t.glob("checkpoint-*")), key=lambda n: int(n.split("-")[1])) if t.exists() else []


def tensors_sha(adapter_dir):
    from safetensors.torch import load_file
    t = load_file(str(Path(adapter_dir) / "adapter_model.safetensors"))
    h = hashlib.sha256()
    for k in sorted(t):
        h.update(k.encode()); h.update(t[k].float().numpy().tobytes())
    return h.hexdigest()


def metrics(rep_part):
    """Evaluation numbers only (losses, generation metrics); wall-clock fields differ between processes."""
    drop = ("_runtime", "_per_second", "_preparation_time")
    return {s: {k: v for k, v in d.items() if not k.endswith(drop)} for s, d in rep_part.items()}


def file_sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Harness:
    def __init__(self, trainer, work):
        self.trainer, self.work = Path(trainer).resolve(), Path(work).resolve()
        self.work.mkdir(parents=True, exist_ok=True)
        self.export = self.work / "synthetic-export"
        make_export(self.export)
        self.ref = None
        self.results = {}

    def compare_to_ref(self, run, out=None, last_pid_only=True):
        """Final weights/eval identical to the uninterrupted reference; every step run after a resume
        has the same LoRA parameter fingerprint as the reference at that step."""
        out = Path(out or run.output)
        ref = self.ref
        ev = run.ev()
        steps = [e for e in ev if e["event"] == "step"]
        mism = [e["step"] for e in steps if ref["params"].get(e["step"]) != e["params"]]
        rep = json.loads((out / "lora-report.json").read_text()) if (out / "lora-report.json").exists() else None
        facts = {
            "steps_recorded": len(steps),
            "step_fingerprint_mismatches": mism,
            "final_global_step": max((e["step"] for e in steps), default=None),
            "adapter_tensors_equal_ref": (out / "adapter").exists() and tensors_sha(out / "adapter") == ref["adapter"],
            "after_eval_equal_ref": bool(rep) and metrics(rep["after"]) == ref["after"],
            "before_eval_equal_ref": bool(rep) and metrics(rep["before"]) == ref["before"],
            "logged_losses_equal_ref": self.losses(ev) == ref["losses"],
            "train_result": rep and rep.get("train_result"),
        }
        tr = (rep or {}).get("train_result") or {}
        # A train_loss that differs from the uninterrupted run must be labelled as partial in the report.
        facts["train_loss_equal_ref_or_labelled_partial"] = (tr.get("train_loss") == ref["train_result"]["train_loss"]
                                                             or "partial" in str(tr.get("scope", "")))
        ok = (not mism and facts["adapter_tensors_equal_ref"] and facts["after_eval_equal_ref"]
              and facts["before_eval_equal_ref"] and facts["final_global_step"] == ref["max_step"]
              and facts["train_loss_equal_ref_or_labelled_partial"])
        return ok, facts

    @staticmethod
    def losses(ev):
        d = {}
        for e in ev:
            if e["event"] == "log" and "loss" in e["logs"]:
                d[e["step"]] = e["logs"]["loss"]
        return d

    def record(self, name, ok, run, **facts):
        self.results[name] = {"pass": bool(ok), "attempts": run.attempts if run else [], **facts}
        print(("PASS " if ok else "FAIL ") + name + " " + json.dumps(facts, default=str)[:900], flush=True)

    # ---------------------------------------------------------------- scenarios
    def s_ref(self):
        r = Run(self, "ref")
        a = r.launch()
        ev = r.ev()
        steps = [e for e in ev if e["event"] == "step"]
        rep = json.loads((r.output / "lora-report.json").read_text())
        self.ref = {"params": {e["step"]: e["params"] for e in steps}, "adapter": tensors_sha(r.output / "adapter"),
                    "after": metrics(rep["after"]), "before": metrics(rep["before"]), "losses": self.losses(ev),
                    "max_step": max(e["step"] for e in steps), "train_result": rep["train_result"],
                    "baseline_sha": file_sha(r.output / "baseline-report.json"),
                    "generations_before_sha": file_sha(r.output / "generations-before.json")}
        ok = a["rc"] == 0 and a["done"] and self.ref["max_step"] == 21 and r.ckpts() == ["checkpoint-20", "checkpoint-21"]
        self.record("ref_uninterrupted", ok, r, max_step=self.ref["max_step"], checkpoints_kept=r.ckpts(),
                    adapter_sha=self.ref["adapter"][:16], train_result=self.ref["train_result"],
                    losses=self.ref["losses"])

    def _kill_then_resume(self, name, fault, expect_resume, mutate=None, out2=None):
        r = Run(self, name)
        a1 = r.launch(fault=fault)
        before_mut = r.ckpts()
        info = mutate(r) if mutate else None
        src = out2(r) if out2 else r.output
        base_sha = file_sha(src / "baseline-report.json") if (src / "baseline-report.json").exists() else None
        gen_sha = file_sha(src / "generations-before.json") if base_sha else None
        a2 = r.launch(output=out2(r) if out2 else None)
        out = out2(r) if out2 else r.output
        ok, facts = self.compare_to_ref(r, out)
        ok = ok and a1["rc"] == -signal.SIGKILL and a2["rc"] == 0 and a2["resume_from"] is not None \
            and a2["resume_from"].endswith(expect_resume)
        # The baseline stage is cached: a resume may rewrite the files but must not change their bytes.
        baseline_same = base_sha is None or (file_sha(out / "baseline-report.json") == base_sha and
                                             file_sha(out / "generations-before.json") == gen_sha)
        ok = ok and baseline_same
        self.record(name, ok, r, checkpoints_at_kill=before_mut, mutation=info, resumed_from=a2["resume_from"],
                    expected_resume=expect_resume, baseline_bytes_unchanged_by_resume=baseline_same,
                    kept_after=r.ckpts(out), quarantine=sorted(p.name for p in (out / "trainer").glob("quarantine/*"))
                    if (out / "trainer" / "quarantine").exists() else [], **facts)

    def s_a1(self):
        self._kill_then_resume("a1_sigkill_after_step12", {"kill_after_step": 12}, "checkpoint-10")

    def s_a2(self):
        r = Run(self, "a2_random_sigkills")
        rnd = random.Random(int(os.environ.get("T7H_SEED", "3")))
        for i in range(3):
            r.launch(kill_after_s=rnd.uniform(5.0, 12.0), step_sleep=0.4)
        final = r.launch(step_sleep=0.4)
        ok, facts = self.compare_to_ref(r)
        ok = ok and final["rc"] == 0
        self.record("a2_random_wallclock_sigkills", ok, r, resumes=[a["resume_from"] for a in r.attempts],
                    rcs=[a["rc"] for a in r.attempts], **facts)

    def s_b(self):
        self._kill_then_resume("b1_kill_writing_optimizer_pt@15", {"partial_torch_save": ["optimizer.pt", 15]}, "checkpoint-10")
        self._kill_then_resume("b2_kill_writing_adapter_safetensors@15", {"partial_adapter": 15}, "checkpoint-10")
        self._kill_then_resume("b3_kill_after_files_before_seal@15", {"kill_before_seal": "checkpoint-15"}, "checkpoint-10")
        self._kill_then_resume("b4_kill_writing_seal_tmp@15", {"kill_in_seal": "checkpoint-15"}, "checkpoint-10")
        self._kill_then_resume("b5_kill_mid_rotation_deleting_checkpoint-5", {"kill_in_rotation": "checkpoint-5"}, "checkpoint-15")

    def _corrupt(self, target, how):
        def mutate(r):
            p = r.output / "trainer" / target[0] / target[1]
            size = p.stat().st_size
            if how == "truncate":
                with open(p, "r+b") as s:
                    s.truncate(size // 2)
            elif how == "flip":
                with open(p, "r+b") as s:
                    s.seek(size // 2); b = s.read(1); s.seek(size // 2); s.write(bytes([b[0] ^ 0xFF]))
            elif how == "badjson":
                p.write_text("{not json")
            elif how == "wrongstep":
                st = json.loads(p.read_text()); st["global_step"] = 999; p.write_text(json.dumps(st))
            elif how == "delete":
                p.unlink()
            return "%s %s/%s (%d B)" % (how, target[0], target[1], size)
        return mutate

    def s_c(self):
        K = {"kill_after_step": 17}
        self._kill_then_resume("c1_truncated_adapter_newest", K, "checkpoint-10",
                               self._corrupt(("checkpoint-15", "adapter_model.safetensors"), "truncate"))
        self._kill_then_resume("c2_truncated_optimizer_newest", K, "checkpoint-10",
                               self._corrupt(("checkpoint-15", "optimizer.pt"), "truncate"))
        self._kill_then_resume("c3_same_size_bitflip_optimizer_newest", K, "checkpoint-10",
                               self._corrupt(("checkpoint-15", "optimizer.pt"), "flip"))
        self._kill_then_resume("c4_invalid_trainer_state_json_newest", K, "checkpoint-10",
                               self._corrupt(("checkpoint-15", "trainer_state.json"), "badjson"))
        self._kill_then_resume("c5_seal_file_missing_newest", K, "checkpoint-10",
                               self._corrupt(("checkpoint-15", "complete-files.json"), "delete"))
        # Both retained checkpoints corrupt: the only correct outcomes are an explicit refusal or an
        # explicit operator-approved restart. Silently starting from step 0 is a failure.
        r = Run(self, "c6_all_checkpoints_corrupt")
        r.launch(fault=K)
        at_kill = r.ckpts()
        for c in at_kill:
            self._corrupt((c, "optimizer.pt"), "truncate")(r)
        a2 = r.launch()
        ev = r.ev()
        pid2 = [e["pid"] for e in ev if e["event"] == "start"][-1]
        trained_again = [e["step"] for e in ev if e["event"] == "step" and e["pid"] == pid2]
        evidence_left = sorted(str(p.relative_to(r.output)) for p in (r.output / "trainer").rglob("checkpoint-*") if p.is_dir())
        refused = a2["rc"] not in (0, None) and not trained_again
        ok = refused and len(evidence_left) == len(at_kill)
        self.record("c6_all_checkpoints_corrupt_refuses_not_silent_restart", ok, r, checkpoints_at_kill=at_kill,
                    second_attempt_rc=a2["rc"], second_attempt_tail=a2["tail"], resume_from=a2["resume_from"],
                    steps_trained_in_second_attempt=trained_again[:3] + (["..."] if len(trained_again) > 3 else []),
                    corrupt_checkpoints_still_on_disk=evidence_left)

    def s_d(self):
        # Runtime restart: a new process sees only the persisted directory at a new path (old VM-local state gone).
        def move(r):
            new = r.dir / "durable" / "after-restart" / "t7-lora-run"
            new.parent.mkdir(parents=True)
            shutil.copytree(r.output, new, symlinks=False)
            shutil.rmtree(r.output)
            return "copied output to %s and deleted the original" % new.relative_to(r.dir)
        self._kill_then_resume("d1_runtime_restart_fresh_process_copied_dir", {"kill_after_step": 13}, "checkpoint-10",
                               move, out2=lambda r: r.dir / "durable" / "after-restart" / "t7-lora-run")
        self._kill_then_resume("d2_kill_after_training_before_adapter_seal", {"kill_before_seal": "adapter"}, "checkpoint-21")
        # d3: kill during post-training generation; adapter + training-complete.json already persisted.
        r = Run(self, "d3_kill_during_after_eval")
        a1 = r.launch(fault={"kill_in_after_eval": True})
        a2 = r.launch()
        ok, facts = self.compare_to_ref(r)
        ok = ok and a1["rc"] == -signal.SIGKILL and a2["rc"] == 0
        self.record("d3_kill_during_after_eval", ok, r, resume_from=a2["resume_from"], **facts)

    def s_e(self):
        def refused(name, **launch):
            r = Run(self, name)
            a = r.launch(**launch)
            ev = r.ev()
            trained = [e for e in ev if e["event"] == "step"]
            out = Path(launch.get("output") or r.output)
            ok = a["rc"] not in (0, None) and not trained
            self.record(name, ok, r, rc=a["rc"], tail=a["tail"], steps_trained=len(trained),
                        output_created=out.exists())
        refused("e1_refuse_output_not_on_durable_storage", durable=False)
        r_dir = self.work / "e2_refuse_unmounted_durable_root"
        refused("e2_refuse_unmounted_durable_root",
                env_extra={"ARAM_DURABLE_OUTPUT_ROOT": str(r_dir / "not-mounted-drive")},
                output=str(r_dir / "not-mounted-drive" / "MyDrive" / "t7-lora-run"))
        refused("e3_refuse_checkpointing_disabled", disable_save=True)
        ref_root = {"ARAM_DURABLE_OUTPUT_ROOT": str(self.work / "ref" / "durable")}
        refused("e4_refuse_reuse_of_existing_output_without_resume", env_extra=ref_root,
                output=str(self.work / "ref" / "durable" / "t7-lora-run"), resume=False)
        refused("e5_refuse_resume_with_different_run_identity", env_extra=ref_root,
                output=str(self.work / "ref" / "durable" / "t7-lora-run"), gen_tokens=5)

    def s_z(self):
        # Control: two uninterrupted runs must agree bitwise, otherwise fingerprint comparisons mean nothing.
        r = Run(self, "z_determinism_control")
        a = r.launch()
        ok, facts = self.compare_to_ref(r)
        self.record("z_determinism_control_second_uninterrupted_run", ok and a["rc"] == 0, r, **facts)

    def run(self, only=None):
        self.s_ref()
        groups = {"z": self.s_z, "a1": self.s_a1, "a2": self.s_a2, "b": self.s_b, "c": self.s_c, "d": self.s_d, "e": self.s_e}
        for k, f in groups.items():
            if not only or k in only:
                f()
        summary = {"trainer": str(self.trainer), "trainer_sha256": file_sha(self.trainer),
                   "passed": sum(v["pass"] for v in self.results.values()), "total": len(self.results),
                   "results": self.results}
        (self.work / "results.json").write_text(json.dumps(summary, indent=1, default=str))
        print("SUMMARY %d/%d PASS (trainer sha256 %s)" % (summary["passed"], summary["total"], summary["trainer_sha256"][:16]))
        return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    if "--worker" in sys.argv:
        worker()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trainer", default=str(REPO / "data/candidates/p02-r1/t7_lora.py"))
    ap.add_argument("--work", default="/tmp/t7-fault-injection")
    ap.add_argument("--only", default="", help="comma list of groups: z,a1,a2,b,c,d,e (ref always runs)")
    a = ap.parse_args()
    raise SystemExit(Harness(a.trainer, a.work).run([x for x in a.only.split(",") if x]))
