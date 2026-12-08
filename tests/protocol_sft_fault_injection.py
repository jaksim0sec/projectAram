"""Fault-injection harness for the persistence/resume path of aram_runtime/protocol_sft.py.

Same method as tests/t7_fault_injection.py (whose driver classes are imported, not copied): the real
protocol_sft.train() code path runs in a child process that is killed with a real SIGKILL at chosen points.
Substitutions, confined to this harness: tiny random Llama (fixed seed) instead of a real base model, synthetic
word-level tokenizer, synthetic chat rows instead of protocol_data.example_rows, torch.cuda.is_available()
answers True only when called from protocol_sft.py, TrainingArguments(use_cpu=True) (fp16 flag kept).
LoRA config, batch/accumulation, lr, SAVE_STEPS and KEEP_CHECKPOINTS are NOT changed. --steps 21 is passed so
that the run has the same length as the T7 harness (21 optimizer steps).

usage: python tests/protocol_sft_fault_injection.py [--target aram_runtime/protocol_sft.py] [--work DIR] [--only z,a1,...]
       With a pre-fix protocol_sft.py (save_strategy="no", no --resume) the resume/refusal scenarios fail, which
       is the point of the comparison.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import random
import shutil
import signal
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("t7_fault_injection", HERE.parent / "t7_fault_injection.py")
t7h = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t7h)
STEPS = 21
WORDS = ["w%d" % i for i in range(60)]


def worker():
    cfg = json.loads(os.environ["PSH_CFG"])
    target = Path(cfg["target"]).resolve()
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
    torch.backends.mkldnn.enabled = False
    sys.path.insert(0, str(REPO))
    import aram_runtime.protocol_sft as m
    if Path(m.__file__).resolve() != target:
        raise SystemExit("loaded %s, expected %s" % (m.__file__, target))
    PS = str(target)
    real_avail = torch.cuda.is_available
    torch.cuda.is_available = lambda: True if sys._getframe(1).f_code.co_filename == PS else real_avail()
    torch.cuda.get_device_name = lambda *a, **k: "cpu-harness"

    from tokenizers import Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast, LlamaConfig, LlamaForCausalLM
    import transformers
    specials = ["[UNK]", "<|im_start|>", "<|im_end|>", "<|end_of_text|>"]
    vocab = {t: i for i, t in enumerate(specials + ["user", "assistant", "system"] + WORDS)}
    tk = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    tk.pre_tokenizer = pre_tokenizers.WhitespaceSplit()
    tok = PreTrainedTokenizerFast(tokenizer_object=tk, unk_token="[UNK]", eos_token="<|im_end|>",
                                  pad_token="<|end_of_text|>", additional_special_tokens=specials[1:3])
    tok.chat_template = ("{% for m in messages %}<|im_start|> {{ m.role }} {{ m.content }} <|im_end|> {% endfor %}"
                         "{% if add_generation_prompt %}<|im_start|> assistant {% endif %}")

    class TinyTokenizerAuto:
        @staticmethod
        def from_pretrained(*a, **k):
            return tok

    class TinyAuto:
        @staticmethod
        def from_pretrained(*a, torch_dtype=None, **k):
            torch.manual_seed(1234)
            conf = LlamaConfig(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                               num_attention_heads=4, num_key_value_heads=4, max_position_embeddings=2048,
                               pad_token_id=vocab["<|end_of_text|>"], eos_token_id=vocab["<|im_end|>"])
            return LlamaForCausalLM(conf).to(torch_dtype or torch.float32)
    transformers.AutoTokenizer = TinyTokenizerAuto
    transformers.AutoModelForCausalLM = TinyAuto

    rng = random.Random(11)
    def rows(split):
        n = 56 if split == "train" else 28
        out = []
        for i in range(n):
            req = " ".join(rng.choice(WORDS) for _ in range(rng.randint(3, 8)))
            ans = " ".join(rng.choice(WORDS) for _ in range(rng.randint(2, 5)))
            out.append({"prompt": [{"role": "system", "content": "w1 w2"}, {"role": "user", "content": req}],
                        "completion": [{"role": "assistant", "content": ans}]})
        return out
    m.example_rows = rows

    real_ta = transformers.TrainingArguments.__init__
    def ta(self, *a, **k):
        k["use_cpu"] = True
        if cfg.get("disable_save"):
            k["save_strategy"] = "no"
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
                import time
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
        return ("checkpoint-%d" % step) in str(path) and Path(str(path)).parent.name == "checkpoint-%d" % step

    if "partial_torch_save" in fault:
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
    if "partial_adapter" in fault:
        step = fault["partial_adapter"]
        import peft.peft_model as pm
        real_sf = pm.safe_save_file
        def sf(tensors, filename, *a, **k):
            hit = (in_ckpt(filename, step) if isinstance(step, int)
                   else Path(str(filename)).parent.name == step)     # step may be "adapter" (final adapter dir)
            if hit:
                tmp = str(filename) + ".full"
                real_sf(tensors, tmp, *a, **k)
                data = Path(tmp).read_bytes(); os.remove(tmp)
                with open(filename, "wb") as s:
                    s.write(data[: len(data) // 2]); s.flush(); os.fsync(s.fileno())
                die("partial adapter in %s" % Path(str(filename)).parent.name)
            return real_sf(tensors, filename, *a, **k)
        pm.safe_save_file = sf
    if hasattr(m, "seal_files"):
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
    if "kill_in_rotation" in fault and hasattr(m, "shutil"):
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
        real_eval = transformers.Trainer.evaluate
        def ev(self, *a, **k):
            if (Path(cfg["output"]) / "training-complete.json").exists():
                die("during after-training evaluation")
            return real_eval(self, *a, **k)
        transformers.Trainer.evaluate = ev

    kwargs = dict(max_length=512, steps=STEPS)
    import inspect
    params = inspect.signature(m.train).parameters
    if cfg.get("resume", True) and "resume" in params:
        kwargs["resume"] = True
    for k, v in cfg.get("extra_kwargs", {}).items():
        if k in params:
            kwargs[k] = v
    emit(event="start", kwargs={k: str(v) for k, v in kwargs.items()})
    m.train("tiny-harness-model", cfg["output"], **kwargs)
    emit(event="exit", rc=0)
    raise SystemExit(0)


class PRun(t7h.Run):
    def __init__(self, h, name):
        super().__init__(h, name)
        self.output = self.dir / "durable" / "protocol-sft-run"

    def launch(self, fault=None, output=None, env_extra=None, kill_after_s=None, **cfg):
        out = Path(output or self.output)
        conf = {"target": str(self.h.trainer), "output": str(out), "events": str(self.events),
                "fault": fault or {}, **cfg}
        env = dict(os.environ, PSH_CFG=json.dumps(conf), PYTHONHASHSEED="0", TOKENIZERS_PARALLELISM="false",
                   HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", MKL_CBWR="COMPATIBLE")
        env.pop("ARAM_DURABLE_OUTPUT_ROOT", None)
        if cfg.get("durable", True):
            env["ARAM_DURABLE_OUTPUT_ROOT"] = str(self.dir / "durable")
        env.update(env_extra or {})
        log = self.dir / ("attempt-%d.log" % (len(self.attempts) + 1))
        import subprocess, time
        t0 = time.time()
        with open(log, "w") as lf:
            p = subprocess.Popen([sys.executable, str(HERE), "--worker"], env=env, stdout=lf, stderr=subprocess.STDOUT)
            try:
                rc = p.wait(timeout=kill_after_s) if kill_after_s else p.wait(timeout=1800)
            except subprocess.TimeoutExpired:
                os.kill(p.pid, signal.SIGKILL)
                rc = p.wait()
        text = log.read_text(errors="replace")
        resume = [l.split(" ", 1)[1] for l in text.splitlines() if l.startswith("PROTOCOL_SFT_RESUME ")]
        a = {"rc": rc, "seconds": round(time.time() - t0, 1), "log": str(log.relative_to(self.h.work)),
             "resume_from": resume[-1] if resume else None, "done": "PROTOCOL_SFT_DONE" in text,
             "tail": [l for l in text.splitlines() if l.strip()][-1:]}
        self.attempts.append(a)
        return a


def adapter_dir(out):
    out = Path(out)
    return out / "adapter" if (out / "adapter" / "adapter_model.safetensors").exists() or (out / "adapter").is_dir() \
        else out


def eval_metrics(d):
    # epoch is a progress counter of the evaluating process (absent when that process did not train).
    drop = ("_runtime", "_per_second", "_preparation_time", "epoch")
    return {k: v for k, v in d.items() if not k.endswith(drop)}


class PHarness(t7h.Harness):
    def __init__(self, target, work):
        self.trainer, self.work = Path(target).resolve(), Path(work).resolve()
        self.work.mkdir(parents=True, exist_ok=True)
        self.ref = None
        self.results = {}

    def report(self, out):
        p = Path(out) / "protocol-sft-report.json"
        return json.loads(p.read_text()) if p.exists() else None

    def compare_to_ref(self, run, out=None):
        out = Path(out or run.output)
        ref = self.ref
        ev = run.ev()
        steps = [e for e in ev if e["event"] == "step"]
        mism = [e["step"] for e in steps if ref["params"].get(e["step"]) != e["params"]]
        rep = self.report(out)
        tr = (rep or {}).get("train_result") or {}
        facts = {
            "steps_recorded": len(steps),
            "step_fingerprint_mismatches": mism,
            "final_global_step": max((e["step"] for e in steps), default=None),
            "adapter_tensors_equal_ref": (out / "adapter").is_dir() and t7h.tensors_sha(out / "adapter") == ref["adapter"],
            "legacy_root_adapter_equal_ref": (out / "adapter_model.safetensors").exists()
                                             and t7h.tensors_sha(out) == ref["adapter"],
            "after_eval_equal_ref": bool(rep) and eval_metrics(rep["after"]) == ref["after"],
            "before_eval_equal_ref": bool(rep) and eval_metrics(rep["before"]) == ref["before"],
            "logged_losses_equal_ref": self.losses(ev) == ref["losses"],
            "train_result": tr,
        }
        facts["train_loss_equal_ref_or_labelled_partial"] = (tr.get("train_loss") == ref["train_result"].get("train_loss")
                                                             or "partial" in str(tr.get("scope", "")))
        logs = (rep or {}).get("train_log_history")
        ref_steps = sorted({e["step"] for e in ref["log_history"] if "loss" in e})
        facts["log_history_covers_all_steps"] = bool(logs) and sorted({e["step"] for e in logs if "loss" in e}) == ref_steps
        ok = (not mism and facts["adapter_tensors_equal_ref"] and facts["legacy_root_adapter_equal_ref"]
              and facts["after_eval_equal_ref"] and facts["before_eval_equal_ref"]
              and facts["final_global_step"] == ref["max_step"] and facts["train_loss_equal_ref_or_labelled_partial"]
              and facts["log_history_covers_all_steps"])
        return ok, facts

    losses = staticmethod(t7h.Harness.losses)
    record = t7h.Harness.record

    def s_ref(self):
        r = PRun(self, "ref")
        a = r.launch()
        ev = r.ev()
        steps = [e for e in ev if e["event"] == "step"]
        rep = self.report(r.output)
        self.ref = {"params": {e["step"]: e["params"] for e in steps},
                    "adapter": t7h.tensors_sha(r.output / "adapter") if (r.output / "adapter").is_dir() else None,
                    "after": eval_metrics(rep["after"]) if rep else None,
                    "before": eval_metrics(rep["before"]) if rep else None,
                    "losses": self.losses(ev), "max_step": max((e["step"] for e in steps), default=None),
                    "train_result": (rep or {}).get("train_result") or {},
                    "log_history": (rep or {}).get("train_log_history") or []}
        ok = a["rc"] == 0 and a["done"] and self.ref["max_step"] == STEPS and r.ckpts() == ["checkpoint-20", "checkpoint-21"]
        self.record("ref_uninterrupted", ok, r, max_step=self.ref["max_step"], checkpoints_kept=r.ckpts(),
                    adapter_sha=(self.ref["adapter"] or "")[:16], train_result=self.ref["train_result"],
                    log_history_loss_steps=sorted({e["step"] for e in self.ref["log_history"] if "loss" in e}))

    def _kill_then_resume(self, name, fault, expect_resume, mutate=None, out2=None):
        r = PRun(self, name)
        a1 = r.launch(fault=fault)
        before_mut = r.ckpts()
        info = mutate(r) if mutate else None
        src = out2(r) if out2 else r.output
        base_sha = t7h.file_sha(src / "before-eval.json") if (src / "before-eval.json").exists() else None
        a2 = r.launch(output=out2(r) if out2 else None)
        out = Path(out2(r) if out2 else r.output)
        ok, facts = self.compare_to_ref(r, out)
        ok = ok and a1["rc"] == -signal.SIGKILL and a2["rc"] == 0 and a2["resume_from"] is not None \
            and a2["resume_from"].endswith(expect_resume)
        baseline_same = base_sha is None or t7h.file_sha(out / "before-eval.json") == base_sha
        ok = ok and baseline_same
        self.record(name, ok, r, checkpoints_at_kill=before_mut, mutation=info, resumed_from=a2["resume_from"],
                    expected_resume=expect_resume, before_eval_bytes_unchanged_by_resume=baseline_same,
                    kept_after=r.ckpts(out), quarantine=sorted(p.name for p in (out / "trainer").glob("quarantine/*"))
                    if (out / "trainer" / "quarantine").exists() else [], **facts)

    def s_a1(self):
        self._kill_then_resume("a1_sigkill_after_step12", {"kill_after_step": 12}, "checkpoint-10")

    def s_a2(self):
        r = PRun(self, "a2_random_sigkills")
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

    _corrupt = t7h.Harness._corrupt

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
        r = PRun(self, "c6_all_checkpoints_corrupt")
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
                    second_attempt_rc=a2["rc"], second_attempt_tail=a2["tail"],
                    steps_trained_in_second_attempt=trained_again[:3] + (["..."] if len(trained_again) > 3 else []),
                    corrupt_checkpoints_still_on_disk=evidence_left)

    def s_d(self):
        def move(r):
            new = r.dir / "durable" / "after-restart" / "protocol-sft-run"
            new.parent.mkdir(parents=True)
            shutil.copytree(r.output, new, symlinks=False)
            shutil.rmtree(r.output)
            return "copied output to %s and deleted the original" % new.relative_to(r.dir)
        self._kill_then_resume("d1_runtime_restart_fresh_process_copied_dir", {"kill_after_step": 13}, "checkpoint-10",
                               move, out2=lambda r: r.dir / "durable" / "after-restart" / "protocol-sft-run")
        self._kill_then_resume("d2_kill_writing_final_adapter", {"partial_adapter": "adapter"}, "checkpoint-21")
        r = PRun(self, "d3_kill_during_after_eval")
        a1 = r.launch(fault={"kill_in_after_eval": True})
        a2 = r.launch()
        ok, facts = self.compare_to_ref(r)
        ok = ok and a1["rc"] == -signal.SIGKILL and a2["rc"] == 0
        self.record("d3_kill_during_after_eval", ok, r, **facts)

    def s_e(self):
        def refused(name, **launch):
            r = PRun(self, name)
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
                output=str(r_dir / "not-mounted-drive" / "MyDrive" / "protocol-sft-run"))
        refused("e3_refuse_checkpointing_disabled", disable_save=True)
        ref_root = {"ARAM_DURABLE_OUTPUT_ROOT": str(self.work / "ref" / "durable")}
        refused("e4_refuse_reuse_of_existing_output_without_resume", env_extra=ref_root,
                output=str(self.work / "ref" / "durable" / "protocol-sft-run"), resume=False)
        refused("e5_refuse_resume_with_different_run_identity", env_extra=ref_root,
                output=str(self.work / "ref" / "durable" / "protocol-sft-run"), extra_kwargs={"steps": 20})

    def s_z(self):
        r = PRun(self, "z_determinism_control")
        a = r.launch()
        ok, facts = self.compare_to_ref(r)
        self.record("z_determinism_control_second_uninterrupted_run", ok and a["rc"] == 0, r, **facts)

    def run(self, only=None):
        self.s_ref()
        groups = {"z": self.s_z, "a1": self.s_a1, "a2": self.s_a2, "b": self.s_b, "c": self.s_c, "d": self.s_d, "e": self.s_e}
        for k, f in groups.items():
            if not only or k in only:
                f()
        summary = {"target": str(self.trainer), "target_sha256": t7h.file_sha(self.trainer),
                   "passed": sum(v["pass"] for v in self.results.values()), "total": len(self.results),
                   "results": self.results}
        (self.work / "results.json").write_text(json.dumps(summary, indent=1, default=str))
        print("SUMMARY %d/%d PASS (target sha256 %s)" % (summary["passed"], summary["total"], summary["target_sha256"][:16]))
        return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    if "--worker" in sys.argv:
        worker()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", default=str(REPO / "aram_runtime/protocol_sft.py"))
    ap.add_argument("--work", default="/tmp/protocol-sft-fault-injection")
    ap.add_argument("--only", default="", help="comma list of groups: z,a1,a2,b,c,d,e (ref always runs)")
    a = ap.parse_args()
    raise SystemExit(PHarness(a.target, a.work).run([x for x in a.only.split(",") if x]))
