import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from aram_chain import Generation
from training import aram_v2_self_state_screen as s

class Fake:
    def encode(self,m): return [sum(map(ord,x["content"]))%10000 for x in m]
    def recorded_generate(self,m): return Generation("@conclude\n다음 생각",True),[1,2,3]
def launch(root,uid,source=None):
    p=root/uid; p.mkdir()
    u=dict(phase=1,id=uid,source=source,events=[{"op":"user_event","text":"자료를 살펴보자."}],show=True,
           lifecycle={"resume":False,"new":False},case="fixture",kind="history")
    s.write(p/"launch.json",dict(identity="test",spec=u,source_seal=None if source is None else s.approval.file_hash(root/source/"seal.json"),
                               started=time.time(),boot=s.boot(),launch_id=uid,answers={}))
    return p
class Screen(unittest.TestCase):
    def test_real_chain_worker_and_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=launch(root,"a")
            s.execute(a,None,Fake); self.assertEqual(s.verify(a)[1]["status"],"commit")
            b=launch(root,"b","a"); s.execute(b,None,Fake)
            self.assertEqual(s.verify(b)[1]["status"],"commit")
            self.assertGreater(s.load(b/"input.json")["ticket_revision"],s.load(a/"input.json")["ticket_revision"])
            self.assertEqual(s.load(b/"raw.json")["token_ids"],[1,2,3])
            proc=subprocess.run([sys.executable,"-c","from pathlib import Path; from training.aram_v2_self_state_screen import verify; import sys; verify(Path(sys.argv[1]))",str(a)])
            self.assertEqual(proc.returncode,0)
            with self.assertRaises(ValueError): s.execute(a,None,Fake)
    def test_corrupt_and_partial(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=launch(root,"a"); s.execute(a,None,Fake)
            (a/"raw.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"corrupt"): s.verify(a)
            b=launch(root,"b"); (b/"input.json.tmp-crash").write_text("partial")
            with self.assertRaisesRegex(ValueError,"unsealed"): s.verify(b)
    def test_sigkill(self):
        with tempfile.TemporaryDirectory() as d:
            a=launch(Path(d),"a")
            proc=subprocess.run([sys.executable,"-c","import os,signal,sys; from pathlib import Path; from training.aram_v2_self_state_screen import write; write(Path(sys.argv[1])/'input.json',{'partial':True}); os.kill(os.getpid(),signal.SIGKILL)",str(a)])
            self.assertLess(proc.returncode,0); self.assertTrue((a/"input.json").exists())
            with self.assertRaisesRegex(ValueError,"unsealed"): s.verify(a)
    def test_actual_interrupted_atomic_save(self):
        with tempfile.TemporaryDirectory() as d:
            a=launch(Path(d),"a")
            cmd="import os,signal,sys; from pathlib import Path; from training.aram_v2_self_state_screen import write; os.replace=lambda *x:os.kill(os.getpid(),signal.SIGKILL); write(Path(sys.argv[1])/'input.json', {'partial':True})"
            proc=subprocess.run([sys.executable,"-c",cmd,str(a)])
            self.assertLess(proc.returncode,0)
            self.assertTrue(list(a.glob("input.json.tmp-*")))
            self.assertFalse((a/"input.json").exists())
            with self.assertRaisesRegex(ValueError,"unsealed"): s.verify(a)
    def test_acknowledge_keeps_history_not_projection_scrub(self):
        from aram_chain import Chain
        with tempfile.TemporaryDirectory() as d:
            c=Chain(Path(d)/"db.sqlite",policy=s.POLICY,answers={})
            try:
                uid=c.user_event("처리된 발화")
                self.assertEqual(s.event(c,{"op":"acknowledge_user","text":"처리된 발화"}),{"acknowledged_user":uid})
                self.assertIn(uid,c.inspect()["objects"])
                self.assertNotIn(uid,c.inspect()["pending"])
                with self.assertRaises(ValueError): s.event(c,{"op":"acknowledge_user","text":"처리된 발화"})
            finally: c.close()
    def test_projection(self):
        v=[{"role":"system","content":"same"},{"role":"user","content":"external\n\n"+s.personal_state.HEADER+"\nrow\n\nfrontier"}]
        h=[v[0],{"role":"user","content":"external\n\nfrontier"}]
        self.assertEqual(s.projection(v,h)[1],1)
        with self.assertRaises(ValueError): s.projection(v,[v[0],{"role":"user","content":"other"}])
    def test_schedule(self):
        plan={"cases":[]}; rubric={"lifecycle":{},"operator_events":{},"preservation":[]}
        for group in s.GROUPS:
            for n in range(2):
                cid=group+str(n); plan["cases"].append(dict(id=cid,group=group,history=[{"op":"invoke"},{"op":"invoke"}],stimulus="자극"))
                rubric["lifecycle"][cid]=[dict(resume=False,new=False)]*3
                rubric["operator_events"][cid]=[[],[],[]]
        for probe in s.PROBES:
            rubric["preservation"].append(dict(id=probe,arms=[dict(source=None,events=[],stimulus="자극",show=True,lifecycle=dict(resume=False,new=False))]*2))
        schedule=s.schedule(plan,rubric)
        self.assertEqual([sum(u["phase"]==p for u in schedule) for p in (1,2,3)],[20,20,16])
        self.assertEqual(len({u["id"] for u in schedule}),56)
if __name__=="__main__": unittest.main()
