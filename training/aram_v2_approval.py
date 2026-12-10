"""Offline authenticated review/release receipts; trust roots are operator-owned.

Ed25519 public keys, signatures, and exact artifact hash bindings. The caller
must pin the trusted policy hash from an independent channel, not from a dataset.
No private key creation, signing, model inference, or training in this module.
"""
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

from training.aram_v2_dictionary import need

DOMAIN="aram-v2-production-approval-v1"
ROLES={"author","reviewer","owner","auditor"}

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def digest(data):return sha256(data).hexdigest()

def read_json(path):
    def unique(pairs):
        out={}
        for k,v in pairs:
            need(k not in out,"duplicate approval JSON key")
            out[k]=v
        return out
    return json.loads(Path(path).read_text(encoding="utf-8"),object_pairs_hook=unique)

def message(stage,actor,binding):
    return canonical({"domain":DOMAIN,"stage":stage,"actor":actor,"binding":binding})

def file_hash(path):
    h=sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def run_openssl(args):
    return subprocess.run(["openssl",*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,timeout=10,check=False)

class Authority:
    def __init__(self,workspace,policy_path,expected_sha256):
        self.root=Path(workspace).resolve()
        p=Path(policy_path).resolve()
        need(not p.is_relative_to(self.root),"trust policy must be external to the dataset")
        need(re.fullmatch(r"[0-9a-f]{64}",expected_sha256) is not None and file_hash(p)==expected_sha256,
             "trust policy pin mismatch")
        policy=read_json(p)
        need(set(policy)=={"schema","principals"} and policy["schema"]==DOMAIN,"invalid trust policy")
        self.policy_hash=expected_sha256
        self.principals={}
        seen_keys=set()
        for actor,entry in policy["principals"].items():
            need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}",actor) and
                 set(entry)=={"role","public_key","key_sha256","active"} and entry["role"] in ROLES
                 and type(entry["active"]) is bool,"invalid principal")
            key=(p.parent/entry["public_key"]).resolve()
            need(key.is_relative_to(p.parent) and not key.is_relative_to(self.root) and
                 key.is_file() and file_hash(key)==entry["key_sha256"],"public key pin mismatch")
            # Canonical DER prevents the same key being registered under different PEM formatting.
            # Reject non-Ed25519 algorithms rather than relying on provider defaults.
            der=run_openssl(["pkey","-pubin","-in",str(key),"-outform","DER"])
            need(der.returncode==0 and len(der.stdout)==44 and der.stdout[:12]==bytes.fromhex("302a300506032b6570032100"),
                 "expected Ed25519 public key")
            fingerprint=digest(der.stdout)
            need(fingerprint not in seen_keys,"same public key registered to multiple principals")
            seen_keys.add(fingerprint)
            self.principals[actor]=(entry["role"],entry["active"],key.read_bytes())
        need(all(any(r==role and active for r,active,_ in self.principals.values()) for role in ROLES),"missing independent role")

    def require_actor(self,actor,role):
        need(actor in self.principals and self.principals[actor][:2]==(role,True),"untrusted/revoked actor or wrong role")

    def verify(self,path,stage,role,binding,actor=None):
        p=Path(path)
        need(p.is_file() and p.resolve().is_relative_to(self.root),"missing or external receipt")
        envelope=read_json(p)
        need(set(envelope)=={"domain","stage","actor","binding","signature"} and envelope["domain"]==DOMAIN
             and envelope["stage"]==stage and envelope["binding"]==binding,"receipt binding mismatch")
        name=envelope["actor"]
        self.require_actor(name,role)
        need(actor is None or name==actor,"receipt principal mismatch")
        try:sig=base64.b64decode(envelope["signature"],validate=True)
        except (ValueError,TypeError) as exc:raise ValueError("invalid receipt signature encoding") from exc
        need(len(sig)==64,"invalid Ed25519 signature size")
        with tempfile.TemporaryDirectory(prefix="aram-signature-") as tmp:
            d=Path(tmp)
            (d/"key.pem").write_bytes(self.principals[name][2])
            (d/"message").write_bytes(message(stage,name,binding))
            (d/"signature").write_bytes(sig)
            result=run_openssl(["pkeyutl","-verify","-pubin","-inkey",str(d/"key.pem"),
                                "-rawin","-in",str(d/"message"),"-sigfile",str(d/"signature")])
            need(result.returncode==0,"invalid receipt signature")
        return name

    def plan(self,plan_path,plan):
        for actor in plan["author_ids"]:self.require_actor(actor,"author")
        for actor in plan["reviewer_ids"]:self.require_actor(actor,"reviewer")
        binding={"policy_sha256":self.policy_hash,"plan_sha256":file_hash(plan_path),"dataset_id":plan["dataset_id"],
                 "version":plan["version"],"purpose":"reviewed-data-preparation-only","training_authorized":False}
        return self.verify(self.root/"approvals"/"plan.json","plan","owner",binding)

    def review(self,plan_path,source_path,replay_path,review_path,review):
        binding={"policy_sha256":self.policy_hash,"plan_sha256":file_hash(plan_path),
                 "source_sha256":file_hash(source_path),"replay_sha256":file_hash(replay_path),
                 "review_sha256":file_hash(review_path)}
        reviewer=self.verify(Path(review_path).with_suffix(".signature.json"),"review","reviewer",binding,review["reviewer"])
        adjudicator=review.get("adjudicator")
        if adjudicator is not None:
            need(adjudicator!=reviewer,"adjudicator must be independent of original reviewer")
            self.verify(Path(review_path).with_suffix(".adjudication.signature.json"),"adjudication","reviewer",
                        dict(binding,reviewer=reviewer),adjudicator)
        return reviewer

    def source(self,plan_path,source_path,source):
        binding={"policy_sha256":self.policy_hash,"plan_sha256":file_hash(plan_path),
                 "source_sha256":file_hash(source_path)}
        return self.verify(Path(source_path).with_suffix(".signature.json"),"source","author",binding,source["author"])

    def audit(self,path,binding):
        return self.verify(path,"dataset-audit","auditor",binding)

    def release(self,path,binding):
        return self.verify(path,"dataset-release","owner",binding)
