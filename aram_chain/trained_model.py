"""Offline inference with a sealed experiment-1 LoRA and an explicit base."""
from hashlib import sha256
import json
from pathlib import Path

from . import COGNITION_PROFILE, LEGACY_PROFILE, require, successor
from .model import KananaAdapter, KANANA_REPOSITORY, KANANA_REFERENCE_REVISION


class TrainedKananaAdapter(KananaAdapter):
    @classmethod
    def from_artifacts(cls, model_dir, adapter_dir, *, profile=LEGACY_PROFILE, **options):
        from aram_runtime import protocol_sft as durable
        from peft import PeftModel
        from transformers import AutoTokenizer

        base = Path(model_dir).expanduser().resolve()
        artifact = Path(adapter_dir).expanduser().resolve()
        require(durable.sealed_files_valid(artifact), "invalid trainer adapter seal")
        require(profile in (LEGACY_PROFILE, COGNITION_PROFILE), "unknown runtime profile")
        marker = artifact / "runtime-profile.json"
        expected = {"profile": COGNITION_PROFILE, "encoding": successor.ENCODING}
        require((profile == LEGACY_PROFILE and not marker.exists())
                or (profile == COGNITION_PROFILE and marker.is_file()
                    and durable.read_json(marker) == expected),
                "trainer runtime profile incompatible")
        require((artifact / "adapter_model.safetensors").is_file()
                and not (artifact / "adapter_model.bin").exists(), "safe LoRA weights required")
        config = json.loads((artifact / "adapter_config.json").read_text())
        require(config.get("peft_type") == "LORA" and config.get("task_type") == "CAUSAL_LM",
                "expected causal LM LoRA")
        declared = config.get("base_model_name_or_path")
        require(isinstance(declared, str) and declared, "missing LoRA base identity")
        snapshot_suffix = ("models--" + KANANA_REPOSITORY.replace("/", "--"),
                           "snapshots", KANANA_REFERENCE_REVISION)
        origin = Path(declared)
        same_snapshot = (base.parts[-3:] == snapshot_suffix and
                         (origin.parts[-3:] == snapshot_suffix or declared == KANANA_REPOSITORY))
        require((origin.is_absolute() and origin.resolve() == base) or same_snapshot,
                "supplied base does not match training adapter reference")
        require(not (base / "adapter_config.json").exists(), "standalone base required")
        checkpoint = durable.read_json(artifact / "checkpoint-source.json")
        digest = checkpoint.get("sha256") if isinstance(checkpoint, dict) else None
        require(isinstance(digest, str) and len(digest) == 64
                and all(c in "0123456789abcdef" for c in digest), "missing checkpoint lineage")
        seal = durable.digest(artifact / durable.SEAL)
        result = cls.from_local(base, **options)
        tokenizer = AutoTokenizer.from_pretrained(str(artifact), local_files_only=True,
                                                   trust_remote_code=False)
        require(tokenizer.get_vocab() == result.tokenizer.get_vocab()
                and tokenizer.chat_template == result.tokenizer.chat_template
                and tokenizer.eos_token_id == result.tokenizer.eos_token_id,
                "trainer tokenizer incompatible with base")
        if profile == COGNITION_PROFILE:
            def tokenizer_rules(value):
                data = json.loads(value.backend_tokenizer.to_str())
                return {key: rules for key, rules in data.items()
                        if key not in ("padding", "truncation")}

            require(tokenizer_rules(tokenizer) == tokenizer_rules(result.tokenizer),
                    "trainer tokenization rules incompatible with base")
        combined = PeftModel.from_pretrained(result.model, str(artifact), is_trainable=False,
                                             local_files_only=True)
        result.model = combined.merge_and_unload(safe_merge=True).eval()
        result.tokenizer = tokenizer
        result.runtime_profile = profile
        result.adapter_identity = {"kind": "merged-local-lora", "seal": seal,
                                   "checkpoint_seal": digest,
                                   "loader_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
        return result

    def identify_appraisal(self):
        require(self.runtime_profile == LEGACY_PROFILE, "legacy appraisal is disabled for the cognition profile")
        identity = super().identify_appraisal()
        identity["adapter"] = dict(self.adapter_identity)
        return identity
