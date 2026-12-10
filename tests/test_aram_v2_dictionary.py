"""Dictionary linkage with a bounded mock archive; real registered ZIP tested separately."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
from training import aram_v2_dictionary as d
from training import aram_v2_production as p
from test_aram_v2_production_pipeline import fixture
from test_aram_v2_exp1 import adapter

class DictionaryTests(unittest.TestCase):
    def test_source_linkage_and_no_dictionary_seed_in_runtime_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=fixture(root)[0]
            subject={"subject_id":"s-test","label":"DICT_PRIVATE_SENTINEL","provenance":[{"kind":"test"}],
                     "review_status":"generation_seed","training_allowed":False}
            expression={"expression_id":"e-test","surface":"DICT_PRIVATE_SENTINEL_2","source":{"kind":"test"},
                        "review_status":"generation_seed","training_allowed":False}
            def line(row):return (json.dumps(row)+"\n").encode()
            subjects=line(subject);expressions=line(expression)
            members={"subject_dictionary.jsonl":subjects,"expression_dictionary.jsonl":expressions,
                     **{f"test-{i}.txt":b"test" for i in range(13)}}
            checks="".join(f"{d.digest(b)}  {name}\n" for name,b in members.items()).encode()
            out=io.BytesIO()
            with zipfile.ZipFile(out,"w") as z:
                for name,b in members.items():z.writestr(name,b)
                z.writestr("SHA256SUMS.txt",checks)
            raw=out.getvalue();digest=d.digest(raw)
            path=root/"references"/d.ARCHIVE
            path.parent.mkdir();path.write_bytes(raw)
            pin={"subject":("subject_dictionary.jsonl","subject_id",1,d.digest(subjects)),
                 "expression":("expression_dictionary.jsonl","expression_id",1,d.digest(expressions))}
            d._catalog.cache_clear()
            self.addCleanup(d._catalog.cache_clear)
            with patch.multiple(d,ARCHIVE_SHA256=digest,ARCHIVE_BYTES=len(raw),FILES=pin):
                s=p.load(source)
                refs=[dict(archive_sha256=digest,entry_key="s-test",kind="subject"),
                      dict(archive_sha256=digest,entry_key="e-test",kind="expression")]
                s["dictionary_refs"]=refs;p.write(source,s)
                self.assertEqual(d.verify_refs(root,refs),refs)
                for wrong in (refs+[refs[0]],[dict(refs[0],entry_key="unknown")],[dict(refs[0],archive_sha256="0"*64)]):
                    with self.assertRaises(ValueError):d.verify_refs(root,wrong)
                # Prove source validation really consumes references, not just the standalone module.
                plan,splits,fixtures=p.check_plan(root)
                s["dictionary_refs"]=[dict(refs[0],entry_key="unknown")];p.write(source,s)
                with self.assertRaises(ValueError):p.check_source(root,source,plan,splits,fixtures)
                s["dictionary_refs"]=refs;p.write(source,s)
                replay=p.load(p.replay(root,source,adapter()))
                messages=json.dumps([r["messages"] for r in replay["operations"]],ensure_ascii=False)
                self.assertNotIn("DICT_PRIVATE_SENTINEL",messages)
                self.assertNotIn("s-test",messages)
                self.assertNotIn("e-test",messages)
                path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
                with self.assertRaises(ValueError):p.check_source(root,source,plan,splits,fixtures)

if __name__=="__main__":unittest.main()
