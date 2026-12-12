"""Signed T8 data preparation only. No model, optimizer or training authority."""
from pathlib import Path
import re
import tempfile

from aram_chain import COGNITION_PROFILE, successor, require
from aram_runtime import protocol_sft as durable
from training import aram_v2_exp1 as trainer, aram_v2_production as prod
from training import aram_v2_author as author, aram_v2_approval as approval

SPLITS = ("train", "validation", "sealed")
TRAIN = tuple(f + suffix for f in ("T01", "T17", "T29") for suffix in "ABCDE")
SCHEMA = "cognition-t8-plan-v1"


def plan_for(root, authority):
    require(isinstance(authority, approval.Authority) and root == authority.root,
            "external authority must match workspace")
    path = root / "plan.json"
    plan = prod.load(path)
    require(set(plan) == {"schema", "dataset_id", "version", "author_ids", "reviewer_ids",
                          "tokenizer_sha256", "held", "training_authorized"}
            and plan["schema"] == SCHEMA and plan["dataset_id"] == "cognition-v1"
            and type(plan["version"]) is int and plan["version"] > 0
            and plan["training_authorized"] is False
            and plan["tokenizer_sha256"] == prod.tokenizer_identity(), "invalid T8 plan")
    require(all(type(plan[k]) is list and len(plan[k]) == len(set(plan[k])) == 3
                for k in ("author_ids", "reviewer_ids")), "require independent split principals")
    authority.plan(path, plan)
    require(set(plan["held"]) == {"validation", "sealed"}, "held allocation")
    public = author.orders(None)
    families = {o["family"] for o in public.values()}
    briefs = set()
    for split, prefix in (("validation", "V"), ("sealed", "S")):
        group = plan["held"][split]
        require(set(group) == {prefix + str(i) for i in range(1, 6)}
                and not set(group).intersection(public), "held slot coverage")
        names = {item["family"] for item in group.values()}
        require(len(names) == 1 and not names.intersection(families), "held family overlap")
        families.update(names)
        for slot in group.values():
            require(set(slot) == {"family", "flow", "brief_sha256"} and slot["flow"] in author.FLOWS
                    and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", slot["family"])
                    and re.fullmatch("[0-9a-f]{64}", slot["brief_sha256"])
                    and slot["brief_sha256"] not in briefs, "invalid private order")
            briefs.add(slot["brief_sha256"])
    return plan


def held_draft(source, assignment, split, adapter=None):
    """One private order only. No other held content enters a ticket."""
    require(split in ("validation", "sealed"), "invalid held split")
    key = source["slot"]
    slot = dict(assignment, id=key, pack=split)
    return author._replay_order(source, adapter, {key: slot}, split)


def replay(plan, split, source, adapter):
    i = SPLITS.index(split)
    key = source["slot"]
    require(source.get("writer") == plan["author_ids"][i], "wrong split author")
    if split == "train":
        require(key in TRAIN, "unassigned training slot")
        report = author.draft(source, adapter)
    else:
        report = held_draft(source, plan["held"][split][key], split, adapter)
    require(report["status"] == "pending_review" and report["split"] == split,
            "incomplete or unresolved replay")
    return report


def education_check(report, item):
    """Bind a human finding to actual supervised evidence, never to a model label."""
    slot = report["order"]["id"]
    train = slot in TRAIN
    fields = {"call", "quote", "reason", "shortcut", "owner", "goal_sha256"}
    if train:
        fields.update(("discovery", "self_action", "cause"))
    else:
        fields.add("opportunities")
    require(isinstance(item, dict) and set(item) == fields and
            item["goal_sha256"] == author.digest(author.curriculum.education_brief(slot)),
            "missing or stale education review")
    for field in ("reason", "shortcut", "owner"):
        require(isinstance(item[field], str) and item[field].strip(), "missing education evidence")
    i = item["call"]
    require(type(i) is int and i in report["supervised_indices"], "education requires supervision")
    row = report["evidence"][i]
    quote = item["quote"]
    require(isinstance(quote, str) and len(quote.strip()) >= 2 and
            author.curriculum.in_body(quote, row["target"]), "unlocated education quote")
    if not train:
        axes = item["opportunities"]
        require(isinstance(axes, dict)
                and set(author.curriculum.held_axes(slot)) <= set(axes) <= set(author.curriculum.EXIT_AXES)
                and all(isinstance(v, str) and v.strip() for v in axes.values()),
                "missing held opportunities")
        return
    link = report.get("link")
    if link:
        require(i == link["to"], "review the linked decision")
    require(type(item["discovery"]) is bool and (not item["discovery"] or bool(link)),
            "discovery flag is for linked sources only")
    if slot == "T29B":
        cause = item["cause"]
        require(isinstance(cause, dict) and set(cause) == {"from", "bridge"},
                "missing interest cause")
        author.curriculum.check_link(dict(link_required=True, history="return"),
                                     report["evidence"], dict(cause, to=i, decision=quote))
        require(cause["from"] in report["supervised_indices"], "unsupervised interest formation")
    else:
        require(item["cause"] is None, "unexpected cause")
    action = item["self_action"]
    wrote = any(r["action"] == "self" for r in row["result"]["receipts"])
    require(action == "none" or (action == "grounded_write" and wrote)
            or (action == "justified_nonwrite" and not wrote), "Self review contradicts receipt")


def education_panel(panel):
    require(set(panel) == set(TRAIN) | {p+str(i) for p in "VS" for i in range(1, 6)},
            "incomplete education panel")
    actions = {panel[k][1]["self_action"] for k in TRAIN}
    require({"grounded_write", "justified_nonwrite"} <= actions, "missing Self contrast")
    def identity(row):
        return author.digest([row["messages"], row["target"]])

    for family in ("T01", "T17"):
        members = [panel[k] for k in TRAIN if k.startswith(family)]
        trained = {identity(r["evidence"][i]) for r, _ in members
                   for i in r["supervised_indices"]}
        discoveries = [identity(r["evidence"][r["link"]["from"]])
                       for r, item in members if item["discovery"]]
        require(discoveries and all(d in trained for d in discoveries),
                family + " missing supervised linked discovery")
    for prefix in "VS":
        axes = set().union(*(panel[prefix+str(i)][1]["opportunities"] for i in range(1, 6)))
        require(axes == set(author.curriculum.EXIT_AXES), "incomplete held opportunities " + prefix)


def verify_review(review, report, reviewer):
    require(set(review) == {"reviewer", "decision", "calls", "education"} and review["reviewer"] == reviewer
            and review["decision"] == "accepted" and type(review["calls"]) is list
            and len(review["calls"]) == len(report["evidence"]), "review coverage")
    for call, proof in zip(review["calls"], report["evidence"], strict=True):
        require(set(call) == {"proof_sha256", "criteria"}
                and call["proof_sha256"] == author.digest(proof)
                and set(call["criteria"]) == set(prod.CONTRACT["required_criteria"]),
                "call evidence or criteria mismatch")
        for item in call["criteria"].values():
            require(set(item) == {"status", "evidence"} and item["status"] == "PASS"
                    and isinstance(item["evidence"], str) and item["evidence"].strip(),
                    "missing affirmative review evidence")
    education_check(report, review["education"])


def checked(root, plan, split, key, adapter, authority):
    folder = root / "items" / key
    source, replay_file, review = [folder / (name + ".json") for name in ("source", "replay", "review")]
    files = (source, source.with_suffix(".signature.json"), replay_file, review,
             review.with_suffix(".signature.json"))
    refs = [prod.artifact(root, p) for p in files]
    if split != "train":
        brief = folder / "brief.txt"
        require(prod.artifact(root, brief)["sha256"] == plan["held"][split][key]["brief_sha256"]
                and brief.read_text(encoding="utf-8").strip(), "held brief mismatch")
    data = prod.load(source)
    require(data["slot"] == key, "source substitution")
    authority.source(root / "plan.json", source, {"author": data["writer"]})
    report = replay(plan, split, data, adapter)
    require(approval.canonical(report) == approval.canonical(prod.load(replay_file)), "stale replay")
    decision = prod.load(review)
    verify_review(decision, report, plan["reviewer_ids"][SPLITS.index(split)])
    authority.review(root / "plan.json", source, replay_file, review, decision)
    require(refs == [prod.artifact(root, p) for p in files], "inputs changed")
    return data, report, refs, decision["education"]


def build(root, stage, adapter, authority):
    plan = plan_for(root, authority)
    prod.check_adapter(plan, adapter)
    # Reopen pinned files rather than trusting mutable in-memory tokenizer state.
    adapter = prod.load_production_adapter(adapter.production_tokenizer_path)
    manifest = dict(schema=trainer.SUCCESSOR_SCHEMA, profile=COGNITION_PROFILE,
                    encoding=successor.ENCODING, tokenizer_sha256=prod.tokenizer_identity(),
                    runtime_files=trainer.fingerprint(COGNITION_PROFILE), splits={},
                    review_status="pending_release", replay_status="pass",
                    experiment1_training_authorized=False, fixture_only=False)
    identity = dict(policy=authority.policy_hash, plan=prod.artifact(root, root/"plan.json"),
                    signature=prod.artifact(root, root/"approvals/plan.json"),
                    pipeline={Path(p).name: durable.digest(Path(p)) for p in
                              (__file__, prod.__file__, prod.CONTRACT_PATH, approval.__file__,
                               author.__file__, author.curriculum.__file__, trainer.__file__)},
                    inputs={})
    panel = {}
    prompts = {}
    train = []
    for split in SPLITS:
        path = stage / (split + ".jsonl")
        count = 0
        keys = TRAIN if split == "train" else sorted(plan["held"][split])
        with path.open("xb") as stream:
            for key in keys:
                data, report, refs, education = checked(root, plan, split, key, adapter, authority)
                panel[key] = (report, education)
                identity["inputs"][key] = refs
                if split == "train":
                    train.append(data)
                commands = author.COMMANDS + (("ask",) if data["answers"] is not None else ())
                for index, proof in enumerate(report["evidence"]):
                    prompt = author.digest(proof["input_tokens"])
                    require(prompts.setdefault(prompt, split) == split, "cross-split prompt")
                    if index not in report["supervised_indices"]:
                        continue
                    row = dict(id=f"{key}/{index}", family=report["order"]["family"],
                               role="cognition", profile=COGNITION_PROFILE, encoding=successor.ENCODING,
                               review="accepted", commands=list(commands), replay_sha256=refs[2]["sha256"],
                               messages=proof["messages"], target=proof["target"])
                    stream.write(approval.canonical(row) + b"\n")
                    count += 1
        manifest["splits"][split] = [dict(path=path.name, rows=count, sha256=durable.digest(path))]
    education_panel(panel)
    coverage = []
    for start in range(0, len(train), 5):
        batch = author.check_batch(train[start:start+5], adapter)
        coverage.append({k: batch[k] for k in ("coverage", "matched_openings", "target_tokens", "flows")})
    preflight = trainer.inspect_export(stage, dict(manifest, review_status="approved"), adapter, 4608)
    for name, value in (("manifest", manifest), ("identity", identity),
                        ("coverage", coverage), ("preflight", preflight)):
        prod.write(stage / (name + ".json"), value)
    require(plan_for(root, authority) == plan and
            prod.artifact(root, root/"plan.json") == identity["plan"], "plan changed")
    return manifest, identity


def audit_binding(root, identity, candidate):
    audit_path = root / "approvals/dataset-audit.json"
    audit = prod.load(audit_path)
    require(set(audit) == {"decision", "criteria"} and audit["decision"] == "PASS"
            and set(audit["criteria"]) == set(prod.AUDIT_CRITERIA), "incomplete audit")
    for criterion in audit["criteria"].values():
        require(set(criterion) == {"status", "evidence"} and criterion["status"] == "PASS"
                and isinstance(criterion["evidence"], list) and criterion["evidence"], "audit failed")
        for ref in criterion["evidence"]:
            prod.resolve(root, ref)
    return dict(policy_sha256=identity["policy"], plan_sha256=identity["plan"]["sha256"],
                candidate_seal_sha256=durable.digest(candidate / durable.SEAL),
                manifest_sha256=durable.digest(candidate / "manifest.json"),
                audit_sha256=durable.digest(audit_path), training_authorized=False)


def _same(path, stage):
    require(not path.is_symlink() and not any(p.is_symlink() for p in path.rglob("*"))
            and durable.sealed_files_valid(path)
            and durable.file_hashes(path) == durable.file_hashes(stage), "changed or stale publication")


def prepare(workspace, tokenizer, authority, *, release=False):
    """Rebuild from signed sources before either operation. Never overwrite."""
    root = Path(workspace).resolve()
    require(type(release) is bool and isinstance(authority, approval.Authority)
            and authority.root == root, "invalid preparation authority")
    with prod.locked(root), tempfile.TemporaryDirectory(dir=root, prefix=".t8-") as tmp:
        stage = Path(tmp) / "out"
        stage.mkdir()
        manifest, identity = build(root, stage, tokenizer, authority)
        dest = root / "candidate"
        if release:
            _same(dest, stage)
            binding = audit_binding(root, identity, dest)
            sig = root / "approvals/dataset-audit.signature.json"
            auditor = authority.audit(sig, binding)
            receipt = dict(binding, auditor=auditor, audit_signature_sha256=durable.digest(sig))
            owner_sig = root / "approvals/dataset-release.signature.json"
            owner = authority.release(owner_sig, receipt)
            prod.write(stage / "release.json", dict(receipt, owner=owner,
                       owner_signature_sha256=durable.digest(owner_sig)))
            manifest["review_status"] = "approved"
            prod.write(stage / "manifest.json", manifest)
            dest = root / "released"
        if dest.exists():
            _same(dest, stage)
        else:
            prod.publish(stage, dest)
        return dest
