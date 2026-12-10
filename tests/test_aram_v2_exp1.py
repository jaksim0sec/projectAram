"""CPU structural tests; fake tokenizer is not actual Kanana evidence."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from aram_chain import manual, appraisal, episode
from aram_chain.model import LocalTransformersAdapter
from training.aram_v2_exp1 import check_row, encode, inspect_export, fingerprint, SCHEMA
from aram_runtime import protocol_sft as durable


class Tokenizer:
    all_special_ids = [1]
    all_special_tokens = ["<EOS>"]
    eos_token_id = 1
    def encode(self, value, add_special_tokens=False):
        return [ord(c)+100 for c in value]
    def decode(self, ids, **kwargs):
        return "".join(chr(i-100) if i != 1 else "<EOS>" for i in ids)
    def apply_chat_template(self, messages, tokenize, add_generation_prompt, thinking_mode):
        assert add_generation_prompt and thinking_mode == "no_think"
        text = "\n".join(x["content"] for x in messages) + "\nASSISTANT:"
        return self.encode(text) if tokenize else text


def adapter():
    model = SimpleNamespace(config=SimpleNamespace(max_position_embeddings=8192),
                            generation_config=SimpleNamespace(eos_token_id=[1]))
    return LocalTransformersAdapter(model,Tokenizer(),max_input_tokens=4096,max_new_tokens=512)


def row(role, family, reverse=False):
    common = dict(id=f"{family}-{role}-{reverse}", family=family, role=role,
                  review="accepted",replay_sha256="a"*64)
    if role == "cognition":
        return dict(common, commands=["say"],messages=[{"role":"system","content":manual(("say",))},
                   {"role":"user","content":f"실행 계기: {family}"}],
                   target="@conclude\n이 문제는 더 생각하지 않아도 된다.")
    symbols = ("A","B","C","D")
    if role == "appraisal":
        messages,mapping = appraisal.messages_for({"example":family},symbols,reverse)
        gold, target = appraisal.KOREAN[0],mapping[appraisal.LABELS[0]]
    else:
        mapping = dict(zip(reversed(symbols) if reverse else symbols,episode.LABELS))
        messages = [{"role":"system","content":episode.SYSTEM},{"role":"user","content":
                     json.dumps({"current":family,"episode":"과거 경험","choices":mapping},ensure_ascii=False)}]
        gold,target = episode.LABELS[0],next(k for k,v in mapping.items() if v==episode.LABELS[0])
    return dict(common,messages=messages,target=target,symbols=list(symbols),
                gold_label=gold,pair_id=f"{family}-{role}")


class ExperimentIntakeTests(unittest.TestCase):
    def test_cognitive_mask_and_eos(self):
        a=adapter()
        r=row("cognition","one")
        data=encode(a,r,4608)
        prefix=a.encode(r["messages"])
        self.assertEqual(data["input_ids"][:len(prefix)],prefix)
        self.assertEqual(data["labels"][:len(prefix)],[-100]*len(prefix))
        self.assertEqual(data["labels"][len(prefix):],a.tokenizer.encode(r["target"])+[1])
    def test_scoring_target_only_and_no_eos(self):
        for role in ("appraisal","relevance"):
            for reverse in (False,True):
                r=row(role,"one",reverse)
                data=encode(adapter(),r,4608)
                self.assertEqual([v for v in data["labels"] if v!=-100],Tokenizer().encode(r["target"]))
    def test_invalid_grammar_review_and_lengths(self):
        r=row("cognition","one")
        with self.assertRaises(ValueError):
            check_row(dict(r,target="missing conclude"))
        with self.assertRaises(ValueError):
            check_row(dict(r,review="pending"))
        with self.assertRaises(ValueError):
            encode(adapter(),r,10)
        with self.assertRaises(ValueError):
            check_row(dict(row("appraisal","one"),target="D"))
    def test_manifest_and_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            manifest=dict(schema=SCHEMA,runtime_files=fingerprint(),review_status="approved",
                          replay_status="pass",splits={})
            def put(split,family):
                records=[row("cognition",family)]+[row(role,family,reverse)
                         for role in ("appraisal","relevance") for reverse in (False,True)]
                p=root/(split+".jsonl")
                p.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in records),encoding="utf-8")
                manifest["splits"][split]=[dict(path=p.name,sha256=durable.digest(p),rows=len(records))]
            for split in ("train","validation","sealed"):
                put(split,split)
            report=inspect_export(root,manifest,adapter(),4608)
            self.assertEqual(report["train"]["rows"],{"cognition":1,"appraisal":2,"relevance":2})
            put("sealed","train")
            with self.assertRaises(ValueError):
                inspect_export(root,manifest,adapter(),4608)


    def test_disk_global_index_rejects_exact_duplicates_and_invalid_pairs(self):
        import copy
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def standard(split):
                return [row("cognition",split)]+[row(role,split,reverse)
                        for role in ("appraisal","relevance") for reverse in (False,True)]
            def run(changes=None):
                manifest=dict(schema=SCHEMA,runtime_files=fingerprint(),review_status="approved",
                              replay_status="pass",splits={})
                for split in ("train","validation","sealed"):
                    records=standard(split)
                    if changes:records=changes(split,records)
                    # Split scoring pairs across two shards deliberately.
                    manifest["splits"][split]=[]
                    for i,batch in enumerate((records[:3],records[3:])):
                        if not batch:continue
                        p=root/(split+str(i)+".jsonl")
                        p.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in batch),encoding="utf-8")
                        manifest["splits"][split].append(dict(path=p.name,sha256=durable.digest(p),rows=len(batch)))
                return inspect_export(root,manifest,adapter(),4608)
            good=run()
            self.assertEqual(good["train"]["rows"],{"cognition":1,"appraisal":2,"relevance":2})
            def duplicate_id(split,r):
                if split=="train":r[1]["id"]=r[0]["id"]
                return r
            def duplicate_example(split,r):
                if split=="train":r.append(dict(r[0],id="distinct-id"))
                return r
            def missing_pair(split,r):return r[:2]+r[3:] if split=="train" else r
            def wrong_pair(split,r):
                if split=="train":r[2]["pair_id"]="different-pair"
                return r
            def third_pair(split,r):
                if split=="train":
                    x=row("appraisal","another",True);x.update(family="train",pair_id=r[1]["pair_id"])
                    r.append(x)
                return r
            for case in (duplicate_id,duplicate_example,missing_pair,wrong_pair,third_pair):
                with self.subTest(case=case.__name__),self.assertRaises(ValueError):run(case)


if __name__=="__main__":
    unittest.main()
