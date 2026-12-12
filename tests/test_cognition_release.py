"""Temporary mechanical controls. No product histories, keys or exports persist."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training import aram_v2_cognition_release as bridge
from training import aram_v2_author as author, aram_v2_production as prod
from training import aram_v2_exp1 as trainer
from aram_chain import COGNITION_PROFILE, ChainError, successor
from aram_runtime import protocol_sft as durable
from test_aram_v2_approval import TestKeys
from test_cognition_author import pilot_control, flow_source
from test_chain_successor import adapter_for_logic


def exercise(adapter):
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "dataset"
        root.mkdir()
        names = ["fixture-author", "val-author", "sealed-author"]
        reviewers = ["fixture-reviewer", "val-reviewer", "sealed-reviewer"]
        keys = TestKeys(root, Path(tmp) / "trust",
                        {**dict.fromkeys(names[1:], "author"), **dict.fromkeys(reviewers[1:], "reviewer")})
        held = {split: {prefix+str(i): dict(family=prefix+"-private", flow="free",
                         brief_sha256=author.digest([prefix, i])) for i in range(1, 6)}
                for split, prefix in (("validation", "V"), ("sealed", "S"))}
        plan = dict(schema=bridge.SCHEMA, dataset_id="cognition-v1", version=1, held=held,
                    tokenizer_sha256=prod.tokenizer_identity(), training_authorized=False,
                    author_ids=names, reviewer_ids=reviewers)
        for group in held.values():
            for k, item in group.items():
                path = root / "items" / k / "brief.txt"
                path.parent.mkdir(parents=True)
                path.write_text(k, encoding="utf-8")
                item["brief_sha256"] = durable.digest(path)
        prod.write(root / "plan.json", plan)
        keys.plan(plan)
        base = dict(policy_sha256=keys.policy_hash, plan_sha256=durable.digest(root / "plan.json"))
        pilot = author.orders("pilot")
        samples = pilot_control("T01") + pilot_control("T17")
        samples.extend(flow_source(pilot[k], i) for i, k in enumerate(bridge.TRAIN[10:], 10))
        for index, split in enumerate(bridge.SPLITS):
            slots = bridge.TRAIN if not index else sorted(held[split])
            for n, slot in enumerate(slots):
                # Rebind existing artificial CI turns to disjoint test tickets.
                source = samples[n] if not index else flow_source(pilot["T29A"], 20*index+n)
                source.update(slot=slot, writer=names[index])
                if not index and slot.startswith("T17"):
                    source["seed"]["self_text"] = "검사 17"
                turns = source["turns"]
                source["turns"] = []
                for i, turn in enumerate(turns):
                    source["turns"].append({k: v for k, v in turn.items()
                                           if k not in ("output", "ticket_sha256")})
                    report = (bridge.held_draft(source, held[split][slot], split) if index
                              else author.draft(source))
                    turn["ticket_sha256"] = report["next_ticket"]["ticket_sha256"]
                    source["turns"][-1] = turn
                report = bridge.replay(plan, split, source, adapter)
                folder = root / "items" / slot
                s, r, v = [folder/(k+".json") for k in ("source", "replay", "review")]
                prod.write(s, source)
                prod.write(r, report)
                calls = [dict(proof_sha256=author.digest(proof),
                              criteria={k: dict(status="PASS", evidence="CI control only")
                                        for k in prod.CONTRACT["required_criteria"]})
                         for proof in report["evidence"]]
                prod.write(v, dict(reviewer=reviewers[index], decision="accepted", calls=calls))
                bind = dict(base, source_sha256=durable.digest(s))
                keys.sign(folder/"source.signature.json", "source", names[index], bind)
                keys.sign(folder/"review.signature.json", "review", reviewers[index],
                          dict(bind, replay_sha256=durable.digest(r), review_sha256=durable.digest(v)))
        auth = keys.authority
        candidate = bridge.prepare(root, adapter, auth)
        manifest = prod.load(candidate/"manifest.json")
        assert manifest["review_status"] == "pending_release"
        assert not manifest["experiment1_training_authorized"]
        audit = root / "approvals/dataset-audit.json"
        ref = prod.artifact(root, candidate/"coverage.json")
        prod.write(audit, dict(decision="PASS", criteria={
            k: dict(status="PASS", evidence=[ref]) for k in prod.AUDIT_CRITERIA}))
        binding = bridge.audit_binding(root, prod.load(candidate/"identity.json"), candidate)
        sig = audit.with_suffix(".signature.json")
        keys.sign(sig, "dataset-audit", "test-auditor", binding)
        owner = audit.parent/"dataset-release.signature.json"
        receipt = dict(binding, auditor="test-auditor", audit_signature_sha256=durable.digest(sig))
        keys.sign(owner, "dataset-release", "test-owner", receipt)
        dest = bridge.prepare(root, adapter, auth, release=True)
        manifest = prod.load(dest/"manifest.json")
        assert durable.sealed_files_valid(dest) and not manifest["experiment1_training_authorized"]
        assert trainer.inspect_export(dest, manifest, adapter, 4608) == prod.load(dest/"preflight.json")
        assert trainer.profile_identity(manifest)["runtime_profile"]["profile"] == COGNITION_PROFILE
        assert not prod.load(dest/"release.json")["training_authorized"]
        with unittest.TestCase().assertRaisesRegex(ValueError, "receipt binding mismatch"):
            auth.release(owner, dict(receipt, training_authorized=True))
        # Even a locally re-sealed substitution cannot pass fresh reconstruction.
        shard = candidate / "sealed.jsonl"
        original = shard.read_bytes()
        shard.write_bytes(original + b" ")
        durable.seal_files(candidate)
        with unittest.TestCase().assertRaisesRegex(ChainError, "stale publication"):
            bridge.prepare(root, adapter, auth, release=True)
        shard.write_bytes(original)
        durable.seal_files(candidate)
        stale = root/"items/T01A/replay.json"
        prod.write(stale, dict(prod.load(stale), status="approved"))
        with unittest.TestCase().assertRaisesRegex(ChainError, "stale replay"):
            bridge.prepare(root, adapter, auth, release=True)
        assert durable.sealed_files_valid(dest)
        return {s: manifest["splits"][s][0]["rows"] for s in bridge.SPLITS}


class BridgeTests(unittest.TestCase):
    def test_signed_roundtrip(self):
        adapter = adapter_for_logic()
        adapter.production_tokenizer_path = Path(".")
        # Tokenizer-only CI repeats exercise() without either substitution.
        with patch.object(prod, "check_adapter"), patch.object(prod, "load_production_adapter", return_value=adapter):
            self.assertEqual(exercise(adapter)["sealed"], 5)

    def test_review_and_run_boundaries(self):
        with self.assertRaisesRegex(ChainError, "review coverage"):
            bridge.verify_review(dict(reviewer="a", decision="accepted", calls=[]),
                                 {"evidence": [{}]}, "a")
        with self.assertRaisesRegex(ChainError, "version mismatch"):
            trainer.profile_identity(dict(schema=trainer.SUCCESSOR_SCHEMA, profile=COGNITION_PROFILE,
                                           encoding=successor.ENCODING, runtime_files=trainer.fingerprint()))
        self.assertNotIn("runtime_profile", trainer.profile_identity(
            dict(schema=trainer.SCHEMA, runtime_files=trainer.fingerprint())))
