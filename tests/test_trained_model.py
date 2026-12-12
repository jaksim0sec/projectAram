"""Offline tiny Qwen3 + nonzero PEFT weights; exercises the real CLI loader."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

from aram_chain import ChainError, KananaAdapter
from aram_chain.trained_model import TrainedKananaAdapter


@unittest.skipUnless(all(importlib.util.find_spec(module) for module in
                         ("torch", "transformers", "peft")), "requires CPU ML dependencies")
class TrainedAdapterTest(unittest.TestCase):
    def test_real_adapter_logits_generation_identity_and_integrity(self):
        import torch
        from peft import LoraConfig, get_peft_model
        from tokenizers import Tokenizer, models, decoders
        from transformers import Qwen3Config, Qwen3ForCausalLM, PreTrainedTokenizerFast
        from aram_runtime import protocol_sft as durable
        from aram_chain.__main__ import main

        torch.manual_seed(23)
        torch.set_num_threads(1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, tuned = root / "base", root / "adapter"
            vocab = {s:i for i,s in enumerate(["[UNK]", "[EOS]", "A", "B", "C", "D", "input", " "])}
            raw = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
            from tokenizers.pre_tokenizers import Split
            # Preserve separators so decoding a label continuation is literal.
            raw.pre_tokenizer = Split(" ", behavior="isolated")
            raw.decoder = decoders.Fuse()
            tok = PreTrainedTokenizerFast(tokenizer_object=raw, unk_token="[UNK]", eos_token="[EOS]")
            tok.chat_template = "{% for m in messages %}{{ m.content }} {% endfor %}"
            tok.save_pretrained(base)
            config = Qwen3Config(vocab_size=len(vocab), hidden_size=16, intermediate_size=32,
                                 num_hidden_layers=1, num_attention_heads=2, num_key_value_heads=1,
                                 head_dim=8, max_position_embeddings=4096, eos_token_id=1)
            Qwen3ForCausalLM(config).save_pretrained(base)
            reference = get_peft_model(Qwen3ForCausalLM.from_pretrained(base), LoraConfig(
                r=2, lora_alpha=4, target_modules=["v_proj"], task_type="CAUSAL_LM")).eval()
            with torch.no_grad():
                for name, param in reference.named_parameters():
                    if "lora_B" in name:
                        param.normal_(std=.3)
            reference.save_pretrained(tuned)
            tok.save_pretrained(tuned)
            durable.atomic_json(tuned / "checkpoint-source.json", {"sha256":"9"*64})
            durable.seal_files(tuned)
            inp = torch.tensor([[6, 2, 3]])
            with torch.inference_mode():
                expected = reference(inp).logits
                original = KananaAdapter.from_local(base)
                adapted = TrainedKananaAdapter.from_artifacts(base, tuned)
                self.assertFalse(torch.allclose(expected, original.model(inp).logits))
                torch.testing.assert_close(adapted.model(inp).logits, expected, atol=1e-5, rtol=1e-4)
            from aram_chain import COGNITION_PROFILE, successor
            from training import aram_v2_exp1 as trainer
            manifest = dict(schema=trainer.SUCCESSOR_SCHEMA, profile=COGNITION_PROFILE,
                            encoding=successor.ENCODING, runtime_files=trainer.fingerprint(COGNITION_PROFILE))
            identity = trainer.profile_identity(manifest)
            successor_dir = root / "successor"
            successor_dir.mkdir()
            trainer.seal_adapter(successor_dir, reference, tok, "a"*64, identity["runtime_profile"])
            self.assertTrue(trainer.adapter_profile_matches(successor_dir, identity))
            with self.assertRaisesRegex(ChainError, "profile incompatible"):
                TrainedKananaAdapter.from_artifacts(base, successor_dir)
            # Reopen from disk in a clean interpreter without the original PEFT object.
            import subprocess
            import sys
            child = subprocess.run([sys.executable, "-c", """
import json, sys, torch
from aram_chain import COGNITION_PROFILE
from aram_chain.trained_model import TrainedKananaAdapter
torch.set_num_threads(1)
loaded = TrainedKananaAdapter.from_artifacts(sys.argv[1], sys.argv[2], profile=COGNITION_PROFILE)
assert loaded.runtime_profile == COGNITION_PROFILE
assert loaded.adapter_identity["checkpoint_seal"] == "a"*64
with torch.inference_mode():
    print(json.dumps(loaded.model(torch.tensor([[6,2,3]])).logits.tolist()))
""", str(base), str(successor_dir)], text=True, stdout=subprocess.PIPE, check=True, timeout=90)
            torch.testing.assert_close(torch.tensor(json.loads(child.stdout.splitlines()[-1])),
                                       expected, atol=1e-5, rtol=1e-4)
            durable.atomic_json(successor_dir / "runtime-profile.json",
                                {"profile": COGNITION_PROFILE, "encoding": "obsolete"})
            durable.seal_files(successor_dir)
            with self.assertRaisesRegex(ChainError, "profile incompatible"):
                TrainedKananaAdapter.from_artifacts(base, successor_dir, profile=COGNITION_PROFILE)
            self.assertNotEqual(original.identify_appraisal(), adapted.identify_appraisal())
            messages = [{"role":"system","content":"input"},{"role":"user","content":"A"}]
            import time
            scores = adapted.score_labels(messages, tuple("ABCD"), deadline=time.monotonic()+10)
            self.assertEqual(set(scores["log_probs"]), set("ABCD"))
            adapted.max_new_tokens = 2
            self.assertIsInstance(adapted.generate(messages).text, str)
            # Exercise actual CLI loading while isolating random output grammar.
            from unittest.mock import patch
            with patch("aram_chain.Chain.run", return_value=[]) as run, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--model",str(base),"--lora",str(tuned),
                                       "--db",str(root/"chain.db"),"--calls","1"]), 0)
                self.assertIsInstance(run.call_args.args[0], TrainedKananaAdapter)
            with (tuned/"checkpoint-source.json").open("a") as stream:
                stream.write(" ")
            with self.assertRaisesRegex(ChainError, "seal"):
                TrainedKananaAdapter.from_artifacts(base, tuned)
